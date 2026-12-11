from rest_framework import serializers
from typing import TYPE_CHECKING, Dict, Any
from decimal import Decimal
from django.contrib.auth import authenticate
from rest_framework.exceptions import AuthenticationFailed
from .utils import send_verification_email
import cloudinary.uploader
from rest_framework import serializers

# from django.contrib.auth import get_user_model
# User = get_user_model()


from .models import (
    # Category as CategoryType,
    Product as ProductType,
    Cart as CartType,
    Product_cart as ProductCartType,
    User as UserType,
    Order as OrderTypes,
    OrderedProduct as OrderproductTypes,
)

# =====================================================================
# USER SERIALIZERS
# =====================================================================


class GetUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserType
        fields = ["id", "name", "phone", "email", "image", "is_verified"]


class CreateUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserType
        fields = [
            "id",
            "name",
            "username",
            "phone",
            "email",
            "image",
            "password",
            "created_at",
            "updated_at",
        ]

        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {"password": {"write_only": True}}

    def create(self, validated_data: Dict[str, Any]) -> UserType:
        # Extracting password and removing it with .pop() to  Prevents Storing Raw Passwords
        password = validated_data.pop("password", None)

        # Hardcode core account flags directly into payload: force is_verified=False to require email verification, and is_active=True so Django's auth system can recognize the account during login.
        validated_data["is_verified"] = False
        validated_data["is_active"] = (
            True  # Ensure active so your login can read it later
        )

        # 2. Create the user instance with your remaining custom fields
        user = UserType.objects.create(**validated_data)

        # 3. Use Django's built-in tool to safely hash and set the password
        if password:
            user.set_password(password)
            user.save()

        # 4. ◄ NEW TRIGGER: Fire the frontend verification link immediately!
        send_verification_email(user)

        return user


class updateUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserType
        fields = [
            "name",
            "username",
            "phone",
            "email",
            "image",
            "password",
        ]
        extra_kwargs = {"password": {"write_only": True, "required": False}}

    def update(self, instance: "UserType", validated_data: Dict[str, Any]) -> UserType:
        # 1. Pop password before super().update() runs — prevents storing it as plain text
        password = validated_data.pop("password", None)

        # 2. If a new profile image is being uploaded, delete the old one from Cloudinary
        #    to avoid accumulating orphaned files that cost storage money
        new_image = validated_data.get("image")
        if new_image and instance.image:
            old_public_id = instance.image.name
            try:
                cloudinary.uploader.destroy(old_public_id)
            except Exception as e:
                print("DELETE FAILED:", e)

        # 3. Hash and apply the new password if one was provided
        if password:
            instance.set_password(password)

        # 4. Let the parent update() handle all remaining fields and call .save()
        return super().update(instance, validated_data)


# class UpdateUserSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = UserType
#         fields = [
#             "name",
#             "username",
#             "phone",
#             "email",
#             "image",
#             "password",
#         ]
#         extra_kwargs = {"password": {"write_only": True, "required": False}}

#     def update(self, instance: "UserType", validated_data: Dict[str, Any]) -> UserType:
#         # 1. Pop the password so super().update() doesn't write plain text
#         password = validated_data.pop("password", None)

#         # 2. Handle Cloudinary cleanup
#         new_image = validated_data.get("image")
#         if new_image and instance.image:
#             old_public_id = instance.image.name
#             try:
#                 cloudinary.uploader.destroy(old_public_id)
#             except Exception as e:
#                 print("DELETE FAILED:", e)

#         # 3. Hash password safely if a new one was provided
#         if password:
#             instance.set_password(password)

#         # 4. Let super().update() update remaining fields (name, phone, image) and call .save()
#         return super().update(instance, validated_data)


class LoginSerializer(serializers.Serializer):
    # 1. Define the input fields required for logging in
    email = serializers.CharField(write_only=True)
    password = serializers.CharField(
        write_only=True,
        style={
            "input_type": "password"
        },  # Helps browsable API render a password dot-field
    )

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        # 1. Django's authenticate() checks the credentials against the database.
        # user = authenticate(username=email, password=password)
        #    Returns None if wrong — never raises an exception itself.
        #    The "username" kwarg here is just authenticate()'s generic parameter
        #    name; it's matched against whatever USERNAME_FIELD ("email") is.
        user = authenticate(username=email, password=password)

        # 2. Reject invalid credentials — one message for both wrong email and wrong password
        #    (combining them prevents attackers from knowing which field was wrong)
        if not user:
            raise AuthenticationFailed("Invalid email or password.")

        # 3. Reject deactivated accounts
        if not user.is_active:
            raise AuthenticationFailed("This user account has been deactivated.")

        # 4. Reject unverified accounts, but also resend the verification email
        #    so the user isn't stuck if their original link expired
        if not user.is_verified:
            send_verification_email(user)
            raise AuthenticationFailed(
                "Your email is not verified. "
                "A new verification link has been sent to your email."
            )

        # 5. Attach the user object so the view can access it via serializer.validated_data["user"]
        attrs["user"] = user
        return attrs


# =====================================================================
# PRODUCT SERIALIZERS
# =====================================================================


class GetProductSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)
    sizes = serializers.SerializerMethodField()

    class Meta:
        model = ProductType
        fields = [
            "id",
            "name",
            "price",
            "category",
            "sizes",
            "defaultSize",
            "image",
            "new_hit",
            "quantity",
        ]

    def get_sizes(self, obj):
        return ["S", "M", "L", "XL"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.image and (
            str(instance.image).startswith("http://")
            or str(instance.image).startswith("https://")
        ):
            data["image"] = str(instance.image)
        return data


class AdminGetProduct(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)
    sizes = serializers.SerializerMethodField()

    class Meta:
        model = ProductType
        fields = [
            "id",
            "name",
            "price",
            "category",
            "sizes",
            "defaultSize",
            "image",
            "new_hit",
            "quantity",
            "created_at",
            "updated_at",
        ]

    def get_sizes(self, obj):
        return ["S", "M", "L", "XL"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.image and (
            str(instance.image).startswith("http://")
            or str(instance.image).startswith("https://")
        ):
            data["image"] = str(instance.image)
        return data


class CreatProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductType
        fields = [
            "name",
            "price",
            "category",
            "defaultSize",
            "image",
            "new_hit",
            "quantity",
        ]

    def validate_price(self, value: Decimal) -> Decimal:
        # Step: Enforce zero-negative threshold pricing business logic
        if value <= 0:
            raise serializers.ValidationError(
                "Price must be a positive value greater than zero."
            )
        return value

    def create(self, validated_data: Dict[str, Any]) -> ProductType:

        return ProductType.objects.create(**validated_data)


class upddateProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductType
        fields = [
            "name",
            "price",
            "category",
            "defaultSize",
            "image",
            "new_hit",
            "quantity",
        ]

    def update(
        self, instance: "ProductType", validated_data: Dict[str, Any]
    ) -> "ProductType":
        # Delete old image from Cloudinary if a new one is being uploaded
        new_image = validated_data.get("image")
        if new_image and instance.image:
            old_public_id = instance.image.name
            try:
                cloudinary.uploader.destroy(old_public_id)
            except Exception:
                pass  # Don't crash the update if deletion fails

        return super().update(instance, validated_data)


# =====================================================================
# PRODUCT-CART SERIALIZERS (CART ITEMS)
# =====================================================================


# 1. CART ITEM READ (VIEW DETAILS INSIDE THE CART)
class ProductCartDetailsSerializer(serializers.ModelSerializer):
    """Exposes deeply nested item attributes when reading active cart details."""

    # Step: Read product details to view product names/images inside a basket
    product = GetProductSerializer(read_only=True)

    class Meta:
        model = ProductCartType
        fields = ["id", "product", "quantity", "size"]


class AddToCartSerializer(serializers.ModelSerializer):
    """Processes validation logic whenever a user adds a product to a cart."""

    quantity = serializers.IntegerField(default=1)

    class Meta:
        model = ProductCartType
        fields = ["cart", "product", "quantity", "size"]
        validators = []  # ← disables model-level validators
        extra_kwargs = {
            "size": {"required": False, "allow_null": True, "allow_blank": True},
        }

    def get_validators(self):
        # ← THIS is what actually stops DRF's auto-generated UniqueTogetherValidator
        # Without this, DRF ignores validators=[] and still runs its own unique check
        return []

    def validate(self, attrs):
        product = attrs["product"]
        quantity = attrs["quantity"]
        cart = attrs["cart"]

        # Fall back to the product's default size if none was sent
        size = attrs.get("size") or product.defaultSize

        # 1. Check if this exact product+size combo already exists in the cart
        existing_item = ProductCartType.objects.filter(
            cart=cart, product=product, size=size
        ).first()

        # 2. How many units are already sitting in the cart for this line?
        already_in_cart = existing_item.quantity if existing_item else 0

        # 3. Would adding the requested quantity exceed stock?
        total_requested = already_in_cart + quantity

        if total_requested > product.quantity:
            raise serializers.ValidationError(
                f"Cannot add {quantity} more items. You already have {already_in_cart} in your cart, "
                f"and total stock is only {product.quantity}."
            )

        return attrs

    def create(self, validated_data):
        product = validated_data["product"]
        cart = validated_data["cart"]
        quantity = validated_data["quantity"]

        # Fall back to the product's default size if none was sent
        size = validated_data.get("size") or product.defaultSize

        # 1. Try to find an existing cart line for this product+size combo.
        #    If it doesn't exist, create it with the requested quantity.
        #    defaults= only applies on creation, not on lookup.
        cart_item, created = ProductCartType.objects.get_or_create(
            cart=cart,
            product=product,
            size=size,
            defaults={"quantity": quantity},
        )

        if not created:
            # 2. Line already exists — add to the existing quantity instead of duplicating
            cart_item.quantity += quantity
            cart_item.save()

        return cart_item


# =====================================================================
# CART SERIALIZERS
# =====================================================================


# 1. CART VIEW (READ WITH ITEMS LIST)
class CartSerializer(serializers.ModelSerializer):
    """Main overview point linking active consumers to their active items list."""

    # Step: Access child rows via reverse relationship lookup ('product_cart_set')
    items = ProductCartDetailsSerializer(
        source="product_cart_set", many=True, read_only=True
    )
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = CartType
        fields = ["id", "user", "user_email", "items"]


# 2. INITIALIZE CART (CREATE)
class CartCreateSerializer(serializers.ModelSerializer):
    """Used behind the scenes to automate creation hooks, like user registration signals."""

    class Meta:
        model = CartType
        fields = ["user"]

    def create(self, validated_data: Dict[str, Any]) -> "CartType":
        # Step: Standard record creation for new carts
        return CartType.objects.create(**validated_data)


# =====================================================================
# ORDER / OrderedProduct SERIALIZERS
# =====================================================================
class GetOrderedProduct(serializers.ModelSerializer):
    product = GetProductSerializer(read_only=True)

    class Meta:
        model = OrderproductTypes
        fields = ["id", "product", "order", "quantity", "price_at_purchase"]


class GetOrderSerializer(serializers.ModelSerializer):
    items = GetOrderedProduct(source="order_items", many=True, read_only=True)  # ← fix
    user_email = serializers.EmailField(
        source="user.email", read_only=True
    )  # ← add this

    class Meta:
        model = OrderTypes
        fields = [
            "id",
            "status",
            "total_price",
            "user",
            "items",
            "user_email",
            "created_at",
        ]


class AddOrderSerializer(serializers.ModelSerializer):
    items = GetOrderedProduct(source="order_items", many=True, read_only=True)  # ← fix

    class Meta:
        model = OrderTypes
        fields = [
            "id",
            "status",
            "total_price",
            "created_at",
            "updated_at",
            "user",
            "items",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "status",
            "total_price",
            "items",
        ]

    def create(self, validated_data: Dict[str, Any]) -> OrderTypes:
        user = validated_data["user"]

        # 1. Grab all items with product data in ONE database query
        cart_items = ProductCartType.objects.filter(cart__user=user).select_related(
            "product"
        )  # ← fetches product data in the same query

        # Safety check: Prevent an empty checkout
        if not cart_items.exists():
            raise serializers.ValidationError(
                "Your cart is empty. Cannot place an order."
            )

        # 2. Calculate total price
        total_price = sum(item.quantity * item.product.price for item in cart_items)

        # 3. Save the parent Order record
        order = OrderTypes.objects.create(
            user=user,
            status=OrderTypes.StatusChoices.PENDING,
            total_price=total_price,
        )

        # 4. Build order items list AND track stock updates in ONE loop
        order_products_to_create = []
        products_to_update = []

        for item in cart_items:
            # Prepare order line item
            order_products_to_create.append(
                OrderproductTypes(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price_at_purchase=item.product.price,
                )
            )

            # Prepare stock reduction
            item.product.quantity -= item.quantity
            products_to_update.append(item.product)

        # 5. Save order items in one batch call
        OrderproductTypes.objects.bulk_create(order_products_to_create)

        # 6. Save stock updates in one batch call
        ProductType.objects.bulk_update(products_to_update, ["quantity"])

        # 7. Clear the cart
        cart_items.delete()

        return order


# =========================================================================
# API VIEWS
# =========================================================================
# The serializers above live in this module, so the views reuse them directly.
import re
import uuid
from decimal import InvalidOperation

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Receipt
from .utils import send_password_reset_email

User = get_user_model()
SIZE_CHOICES = {"S", "M", "L", "XL"}


def _decode_uid(uidb64):
    return force_str(urlsafe_base64_decode(uidb64))


def _tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "token": str(refresh.access_token),
    }


# -------------------------------------------------------------------------
# ACCOUNT / AUTHENTICATION
# -------------------------------------------------------------------------


class CreateUser(APIView):
    """Register a customer and send the verification email."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "message": "Account created. Check your email to verify it.",
                "user": GetUserSerializer(user).data,
                **_tokens(user),
            },
            status=status.HTTP_201_CREATED,
        )


class ActivateAccountView(APIView):
    """Verify an account with the uid/token from the verification email."""

    permission_classes = [AllowAny]

    def get(self, request):
        uidb64 = request.query_params.get("uid")
        token = request.query_params.get("token")
        if not uidb64 or not token:
            return Response(
                {"detail": "uid and token are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.get(pk=_decode_uid(uidb64))
        except (User.DoesNotExist, ValueError, TypeError, UnicodeDecodeError):
            return Response(
                {"detail": "Invalid verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_verified = True
        if not user.is_active:
            user.is_active = True
        user.save(update_fields=["is_verified", "is_active"])
        return Response({"detail": "Account verified successfully."})


class LoginView(APIView):
    """Authenticate with email/password and return JWT tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        return Response(
            {"user": GetUserSerializer(user).data, **_tokens(user)},
            status=status.HTTP_200_OK,
        )


class UserUpdateView(APIView):
    """Update the authenticated user's profile."""

    permission_classes = [IsAuthenticated]

    def put(self, request):
        return self._update(request, partial=False)

    def patch(self, request):
        return self._update(request, partial=True)

    def _update(self, request, partial):
        serializer = updateUserSerializer(
            request.user, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(GetUserSerializer(user).data)


class PasswordResetRequestView(APIView):
    """Email a reset link; always return 200 to avoid account enumeration."""

    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        if email:
            user = User.objects.filter(email__iexact=email).first()
            if user:
                send_password_reset_email(user)
        return Response({"detail": "If that email exists, a reset link has been sent."})


class PasswordResetConfirmView(APIView):
    """Set a new password using the uid/token from the reset email."""

    permission_classes = [AllowAny]

    def post(self, request):
        uidb64 = request.data.get("uid")
        token = request.data.get("token")
        password = request.data.get("password") or request.data.get("new_password")
        if not uidb64 or not token or not password:
            return Response(
                {"detail": "uid, token and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.get(pk=_decode_uid(uidb64))
        except (User.DoesNotExist, ValueError, TypeError, UnicodeDecodeError):
            return Response(
                {"detail": "Invalid reset link."}, status=status.HTTP_400_BAD_REQUEST
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(password, user)
        except DjangoValidationError as exc:
            return Response(
                {"password": exc.messages}, status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(password)
        user.save(update_fields=["password"])
        return Response({"detail": "Password reset successfully."})


# -------------------------------------------------------------------------
# PRODUCTS
# -------------------------------------------------------------------------


class ProductCreateView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = CreatProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        return Response(
            {
                "message": "Product created successfully.",
                "product": AdminGetProduct(product).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ProductUpdateView(APIView):
    permission_classes = [IsAdminUser]

    def put(self, request, product_id):
        return self._update(request, product_id, partial=False)

    def patch(self, request, product_id):
        return self._update(request, product_id, partial=True)

    def _update(self, request, product_id, partial):
        product = get_object_or_404(ProductType, pk=product_id)
        serializer = upddateProductSerializer(
            product, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        return Response(AdminGetProduct(product).data)


class ProductListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        products = ProductType.objects.select_related("category").all()
        return Response(GetProductSerializer(products, many=True).data)


class ProductDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id):
        product = get_object_or_404(ProductType, pk=product_id)
        return Response(GetProductSerializer(product).data)


# -------------------------------------------------------------------------
# CART
# -------------------------------------------------------------------------


class CartDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, _ = CartType.objects.get_or_create(user=request.user)
        return Response(CartSerializer(cart).data)


class CartAddItemView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        product_id = request.data.get("product_id") or request.data.get("productId")
        if not product_id:
            return Response(
                {"detail": "product_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(request.data.get("quantity", 1))
        except (TypeError, ValueError):
            return Response(
                {"detail": "quantity must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quantity < 1:
            return Response(
                {"detail": "quantity must be at least 1."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        size = request.data.get("size")
        if size and size not in SIZE_CHOICES:
            return Response(
                {"detail": "size must be one of S, M, L, XL."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cart, _ = CartType.objects.get_or_create(user=request.user)
        payload = {"cart": cart.id, "product": product_id, "quantity": quantity}
        if size:
            payload["size"] = size

        serializer = AddToCartSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        return Response(
            {
                "message": "Item added to cart successfully.",
                **ProductCartDetailsSerializer(item).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CartDecrementItemView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, item_id):
        return self._decrement(request.user, item_id)

    def delete(self, request, item_id):
        return self._decrement(request.user, item_id)

    def _decrement(self, user, item_id):
        item = get_object_or_404(ProductCartType, pk=item_id, cart__user=user)
        quantity = (item.quantity or 0) - 1
        if quantity < 1:
            item.delete()
            return Response({"detail": "Item removed from cart.", "removed": True})
        item.quantity = quantity
        item.save(update_fields=["quantity"])
        return Response({"removed": False, **ProductCartDetailsSerializer(item).data})


class CartRemoveItemView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, item_id):
        return self._remove(request.user, item_id)

    def post(self, request, item_id):
        return self._remove(request.user, item_id)

    def _remove(self, user, item_id):
        item = get_object_or_404(ProductCartType, pk=item_id, cart__user=user)
        item.delete()
        return Response({"detail": "Item removed from cart."})


# -------------------------------------------------------------------------
# ORDERS
# -------------------------------------------------------------------------


class OrderCheckoutView(APIView):
    """Create an order from the cart and initialize a Flutterwave payment."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddOrderSerializer(data={"user": request.user.id})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            order = serializer.save()

        secret = getattr(settings, "FLW_SECRET_KEY", None)
        if not secret:
            return Response(
                {
                    "detail": "Order created, but payment is not configured (missing FLW_SECRET_KEY).",
                    "order": GetOrderSerializer(order).data,
                },
                status=status.HTTP_201_CREATED,
            )

        tx_ref = f"order-{order.id}-{uuid.uuid4().hex[:10]}"
        receipt = Receipt.objects.create(
            order=order,
            user=request.user,
            tx_ref=tx_ref,
            amount_paid=order.total_price,
            currency="NGN",
            status=Receipt.StatusChoices.PENDING,
        )

        redirect_url = (getattr(settings, "FRONTEND_DOMAIN", "") or "").rstrip("/")
        payload = {
            "tx_ref": tx_ref,
            "amount": str(order.total_price),
            "currency": "NGN",
            "customer": {
                "email": request.user.email,
                "name": getattr(request.user, "name", "") or request.user.email,
                "phonenumber": getattr(request.user, "phone", "") or "",
            },
            "customizations": {
                "title": "Order Payment",
                "description": f"Payment for order #{order.id}",
            },
            "meta": {
                "order_id": order.id,
                "user_id": request.user.id,
            },
        }
        if redirect_url:
            payload["redirect_url"] = f"{redirect_url}/payment/verify"

        try:
            response = requests.post(
                "https://api.flutterwave.com/v3/payments",
                json=payload,
                headers={
                    "Authorization": f"Bearer {secret}",
                    "Content-Type": "application/json",
                },
                timeout=20,
            )
            flw_payload = response.json()
        except (requests.RequestException, ValueError):
            return Response(
                {
                    "detail": "Order created, but could not initialize payment with Flutterwave.",
                    "order": GetOrderSerializer(order).data,
                    "payment": {
                        "tx_ref": tx_ref,
                        "status": receipt.status,
                        "link": None,
                    },
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if response.status_code not in (200, 201) or flw_payload.get("status") != "success":
            return Response(
                {
                    "detail": flw_payload.get("message", "Order created, but payment initialization failed."),
                    "order": GetOrderSerializer(order).data,
                    "payment": {
                        "tx_ref": tx_ref,
                        "status": receipt.status,
                        "link": None,
                    },
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment_link = (flw_payload.get("data") or {}).get("link")

        return Response(
            {
                "message": "Order created. Proceed to payment.",
                "order": GetOrderSerializer(order).data,
                "payment": {
                    "status": "initialized",
                    "tx_ref": tx_ref,
                    "amount": str(order.total_price),
                    "currency": "NGN",
                    "link": payment_link,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class OrderHistoryListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = (
            OrderTypes.objects.filter(user=request.user)
            .prefetch_related("order_items__product")
            .order_by("-created_at")
        )
        return Response(GetOrderSerializer(orders, many=True).data)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = get_object_or_404(OrderTypes, pk=order_id, user=request.user)
        return Response(GetOrderSerializer(order).data)


# -------------------------------------------------------------------------
# PAYMENT
# -------------------------------------------------------------------------


class PaymentVerifyView(APIView):
    """Verify a Flutterwave transaction and mark its order as paid."""

    permission_classes = [AllowAny]

    def get(self, request):
        return self._verify(
            request.query_params.get("transaction_id")
            or request.query_params.get("id"),
            request.query_params.get("tx_ref"),
        )

    def post(self, request):
        return self._verify(
            request.data.get("transaction_id") or request.data.get("id"),
            request.data.get("tx_ref"),
        )

    def _verify(self, transaction_id, tx_ref):
        secret = getattr(settings, "FLW_SECRET_KEY", None)
        if not secret or not transaction_id:
            return Response(
                {
                    "detail": "transaction_id is required and FLW_SECRET_KEY must be set."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            response = requests.get(
                f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify",
                headers={"Authorization": f"Bearer {secret}"},
                timeout=20,
            )
            payload = response.json()
        except (requests.RequestException, ValueError):
            return Response(
                {"detail": "Could not reach the payment gateway."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if payload.get("status") != "success" or not isinstance(
            payload.get("data"), dict
        ):
            return Response(
                {"detail": payload.get("message", "Payment verification failed.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = payload["data"]
        payment_status = data.get("status", "")
        tx_ref = data.get("tx_ref") or tx_ref

        receipt = Receipt.objects.filter(flw_transaction_id=str(transaction_id)).first()
        if receipt is None and tx_ref:
            receipt = Receipt.objects.filter(tx_ref=tx_ref).first()

        if receipt is None and tx_ref:
            # Fallback for tx_ref values such as "order-42".
            match = re.search(r"(\d+)", str(tx_ref))
            order = (
                OrderTypes.objects.filter(pk=match.group(1)).first() if match else None
            )
            if order:
                receipt = Receipt.objects.create(
                    order=order, user=order.user, tx_ref=tx_ref
                )

        if receipt is None:
            return Response(
                {"detail": "No matching order found for this transaction."},
                status=status.HTTP_404_NOT_FOUND,
            )

        receipt.flw_transaction_id = str(transaction_id)
        if tx_ref:
            receipt.tx_ref = tx_ref
        try:
            receipt.amount_paid = Decimal(str(data.get("amount") or 0))
        except (InvalidOperation, ValueError, TypeError):
            receipt.amount_paid = None
        receipt.currency = data.get("currency")
        receipt.status = (
            Receipt.StatusChoices.SUCCESSFUL
            if payment_status == "successful"
            else Receipt.StatusChoices.FAILED
        )
        receipt.save()

        if receipt.status == Receipt.StatusChoices.SUCCESSFUL:
            OrderTypes.objects.filter(pk=receipt.order_id).update(
                status=OrderTypes.StatusChoices.PAID
            )

        return Response(
            {
                "detail": "Payment verified.",
                "payment_status": receipt.status,
                "order_id": receipt.order_id,
                "amount": str(receipt.amount_paid) if receipt.amount_paid else None,
                "currency": receipt.currency,
                "tx_ref": receipt.tx_ref,
            }
        )
