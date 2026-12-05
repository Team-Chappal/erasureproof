"""Real HTTP traffic against the live shop: sign-ups, checkouts, staff work, deletions.

Every request goes through Oscar's own views, forms, middleware and signals. Nothing is
inserted into the database directly, so whatever the agent later finds was written by the app.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import requests

from erasureproof.world.people import Person


class TrafficError(RuntimeError):
    pass


@dataclass
class OrderResult:
    number: str
    thank_you_url: str


class Browser:
    # The sandbox mounts every shop URL under i18n_patterns; a POST to an unprefixed URL is
    # redirected and loses its body, so all paths carry the language prefix.
    LANG_PREFIX = "/en-gb"

    def __init__(self, base_url: str) -> None:
        self.base = base_url.rstrip("/") + self.LANG_PREFIX
        self.s = requests.Session()

    def _csrf(self) -> str:
        token = self.s.cookies.get("csrftoken")
        if not token:
            raise TrafficError("no csrftoken cookie")
        return token

    def get(self, path: str, **kw) -> requests.Response:
        r = self.s.get(self.base + path, timeout=60, **kw)
        if r.status_code >= 400:
            raise TrafficError(f"GET {path} -> {r.status_code}")
        return r

    def post(self, path: str, data: dict, expect_redirect: bool = True) -> requests.Response:
        payload = {"csrfmiddlewaretoken": self._csrf(), **data}
        r = self.s.post(
            self.base + path,
            data=payload,
            headers={"Referer": self.base + path},
            timeout=60,
            allow_redirects=False,
        )
        if r.status_code >= 400:
            raise TrafficError(f"POST {path} -> {r.status_code}: {r.text[:300]}")
        if expect_redirect and r.status_code not in (301, 302, 303):
            errors = re.findall(r'class="[^"]*(?:error|invalid-feedback)[^"]*"[^>]*>\s*([^<]+)', r.text)
            raise TrafficError(f"POST {path} did not redirect (form errors: {errors[:5]})")
        return r

    def follow(self, r: requests.Response) -> requests.Response:
        root = self.base[: -len(self.LANG_PREFIX)]
        while r.status_code in (301, 302, 303):
            loc = r.headers["Location"]
            r = self.s.get(loc if loc.startswith("http") else root + loc, timeout=60, allow_redirects=False)
        return r


class Customer(Browser):
    def __init__(self, base_url: str, person: Person) -> None:
        super().__init__(base_url)
        self.p = person

    def register(self) -> None:
        self.get("/accounts/login/")
        self.post(
            "/accounts/login/",
            {
                "registration-email": self.p.email,
                "registration-password1": self.p.password,
                "registration-password2": self.p.password,
                "registration-redirect_url": "",
                "registration_submit": "Register",
            },
        )
        self.get("/accounts/profile/edit/")
        self.post(
            "/accounts/profile/edit/",
            {"first_name": self.p.first_name, "last_name": self.p.last_name, "email": self.p.email},
        )

    def login(self) -> None:
        self.get("/accounts/login/")
        self.post(
            "/accounts/login/",
            {"login-username": self.p.email, "login-password": self.p.password, "login_submit": "Log In"},
        )

    def buy(self, product_id: int) -> OrderResult:
        self.get("/basket/")
        self.post(f"/basket/add/{product_id}/", {"quantity": "1"})
        self.get("/checkout/shipping-address/")
        r = self.post(
            "/checkout/shipping-address/",
            {
                "first_name": self.p.first_name,
                "last_name": self.p.last_name,
                "line1": self.p.line1,
                "line4": self.p.city,
                "postcode": self.p.postcode,
                "phone_number": self.p.phone,
                "notes": self.p.delivery_note,
            },
        )
        self.follow(r)
        self.get("/checkout/preview/")
        r = self.post("/checkout/preview/", {"action": "place_order"})
        final = self.follow(r)
        m = re.search(r"order number is\s*<strong>\s*(\d+)", final.text, re.I) or re.search(
            r"Order\s+(\d{6,})\s*:\s*confirmation", final.text
        )
        if not m:
            raise TrafficError("order placed but no order number on the thank-you page")
        return OrderResult(number=m.group(1), thank_you_url=final.url)

    def delete_profile(self) -> None:
        """Oscar's own account-deletion path: customer:profile-delete (ProfileDeleteView)."""
        self.get("/accounts/profile/delete/")
        self.post("/accounts/profile/delete/", {"password": self.p.password})


class Staff(Browser):
    def __init__(self, base_url: str, email: str, password: str) -> None:
        super().__init__(base_url)
        self.email, self.password = email, password

    def login(self) -> None:
        self.get("/accounts/login/")
        self.post(
            "/accounts/login/",
            {"login-username": self.email, "login-password": self.password, "login_submit": "Log In"},
        )

    def add_note(self, order_number: str, message: str) -> None:
        path = f"/dashboard/orders/{order_number}/"
        self.get(path)
        self.post(path, {"order_action": "save_note", "message": message})

    def download_orders_csv(self) -> bytes:
        r = self.get("/dashboard/orders/?response_format=csv")
        if "csv" not in r.headers.get("Content-Type", ""):
            raise TrafficError("dashboard did not return a CSV")
        return r.content
