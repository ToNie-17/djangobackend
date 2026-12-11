import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, transaction

from store.models import Category, Product, Sizes

DEFAULT_SEED_FILE = Path(settings.BASE_DIR).parent / "ecommerceee" / "data" / "db.json"


def _load_products(file_path: Path) -> list[dict]:
    """Load and validate the product list from a JSON seed file."""
    if not file_path.exists():
        raise CommandError(f"Seed file not found: {file_path}")

    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CommandError(f"Invalid JSON in {file_path}: {exc}") from exc

    products = payload.get("products") if isinstance(payload, dict) else payload
    if not isinstance(products, list):
        raise CommandError("Seed JSON must contain a list or a 'products' list.")
    return products


def _resolve_category(name: str, cache: dict[str, Category]) -> Category:
    """Return an existing category case-insensitively or create one."""
    cleaned = str(name).strip()
    if not cleaned:
        raise CommandError("Product entry is missing a valid 'category'.")

    key = cleaned.lower()
    if key not in cache:
        existing = Category.objects.filter(name__iexact=cleaned).first()
        cache[key] = existing or Category.objects.create(name=cleaned.title())
    return cache[key]


def _reset_sequences() -> None:
    """Advance database sequences so subsequent inserts do not collide with seeded IDs."""
    sql_statements = connection.ops.sequence_reset_sql(no_style(), [Category, Product])
    if not sql_statements:
        return
    with connection.cursor() as cursor:
        for statement in sql_statements:
            cursor.execute(statement)


class Command(BaseCommand):
    help = "Seed store products and categories from a JSON catalog file."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=Path,
            default=DEFAULT_SEED_FILE,
            help="Path to the JSON file containing products.",
        )
        parser.add_argument(
            "--quantity",
            type=int,
            default=20,
            help="Stock quantity to assign when a product's JSON quantity is 0 or missing.",
        )

    def handle(self, *args, **options):
        file_path: Path = options["file"]
        default_quantity: int = options["quantity"]
        if default_quantity < 0:
            raise CommandError("--quantity must be 0 or greater.")

        items = _load_products(file_path)
        category_cache = {
            cat.name.lower(): cat for cat in Category.objects.all()
        }

        created_count = 0
        updated_count = 0

        with transaction.atomic():
            for item in items:
                category = _resolve_category(item.get("category", ""), category_cache)
                raw_qty = int(item.get("quantity") or 0)
                quantity = raw_qty if raw_qty > 0 else default_quantity
                default_size = item.get("defaultSize") or Sizes.L
                if default_size not in Sizes.values:
                    raise CommandError(
                        f"Invalid defaultSize '{default_size}' for product {item.get('name')}"
                    )

                defaults = {
                    "name": item["name"],
                    "price": Decimal(str(item["price"])),
                    "category": category,
                    "defaultSize": default_size,
                    "image": item["image"],
                    "new_hit": bool(item.get("new_hit", False)),
                    "quantity": quantity,
                }

                product_id = item.get("id")
                if product_id is not None:
                    _, created = Product.objects.update_or_create(
                        id=product_id, defaults=defaults
                    )
                else:
                    Product.objects.create(**defaults)
                    created = True

                if created:
                    created_count += 1
                else:
                    updated_count += 1

            _reset_sequences()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(items)} products "
                f"(created: {created_count}, updated: {updated_count}). "
                f"Total products in DB: {Product.objects.count()}."
            )
        )
