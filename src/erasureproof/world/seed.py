"""Prepare an empty shop: schema, one country, one product in stock, one staff account.

Run inside the shop's Django environment: `python -m erasureproof.world.seed <staff_email> <password>`.
Customers are NOT created here; they sign up through the live site.
"""

import json
import sys
from decimal import Decimal

import django

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.contrib.sites.models import Site  # noqa: E402
from django.core.management import call_command  # noqa: E402
from oscar.core.loading import get_model  # noqa: E402
from oscar.test.factories import create_product  # noqa: E402


def main(staff_email: str, password: str) -> None:
    call_command("migrate", interactive=False, verbosity=0)
    Site.objects.update_or_create(id=1, defaults={"domain": "127.0.0.1", "name": "Oscar shop"})
    Country = get_model("address", "Country")
    Country.objects.update_or_create(
        iso_3166_1_a2="GB",
        defaults={
            "iso_3166_1_a3": "GBR",
            "iso_3166_1_numeric": "826",
            "printable_name": "United Kingdom",
            "name": "United Kingdom of Great Britain and Northern Ireland",
            "is_shipping_country": True,
        },
    )
    product = create_product(title="The Pragmatic Programmer", price=Decimal("24.99"), num_in_stock=500)
    User = get_user_model()
    staff, _ = User.objects.get_or_create(username="ops", defaults={"email": staff_email})
    staff.email = staff_email
    staff.is_staff = True
    staff.is_superuser = True
    staff.set_password(password)
    staff.save()
    print(json.dumps({"product_id": product.id, "staff_id": staff.id}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
