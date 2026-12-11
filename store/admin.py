from django.contrib import admin

from .models import (
    Cart,
    Category,
    Order,
    OrderedProduct,
    Product,
    Product_cart,
    Receipt,
    User,
)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "name", "phone", "is_verified", "is_staff", "is_active")
    list_filter = ("is_verified", "is_staff", "is_active")
    search_fields = ("email", "name", "phone")
    ordering = ("-created_at",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "category", "quantity", "defaultSize", "new_hit")
    list_filter = ("category", "new_hit", "defaultSize")
    search_fields = ("name",)


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "user")
    search_fields = ("user__email", "user__name")


@admin.register(Product_cart)
class ProductCartAdmin(admin.ModelAdmin):
    list_display = ("id", "cart", "product", "quantity", "size", "created_at")
    list_filter = ("size",)
    search_fields = ("product__name", "cart__user__email")


class OrderedProductInline(admin.TabularInline):
    model = OrderedProduct
    extra = 0
    readonly_fields = ("price_at_purchase",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "total_price", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("user__email", "user__name")
    inlines = [OrderedProductInline]


@admin.register(OrderedProduct)
class OrderedProductAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "product", "quantity", "price_at_purchase")
    search_fields = ("product__name", "order__id")


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "user",
        "status",
        "amount_paid",
        "currency",
        "flw_transaction_id",
        "created_at",
    )
    list_filter = ("status",)
    search_fields = ("flw_transaction_id", "tx_ref", "user__email")
