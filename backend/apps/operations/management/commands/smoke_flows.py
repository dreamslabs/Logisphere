"""Smoke test alur utama Logisphere — jalankan: python manage.py smoke_flows"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.test import Client
from django.test.utils import override_settings
from django.urls import reverse

from apps.operations.models import Warehouse
from apps.tenants.models import Tenant

User = get_user_model()
PASSWORD = "Logisphere123!"


class Command(BaseCommand):
    help = "Uji smoke alur login, navigasi, switch cabang/gudang, dan halaman utama."

    def handle(self, *args, **options):
        with override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"]):
            self._run_smoke()

    def _run_smoke(self):
        failures = []
        passes = []

        def check(label, ok, detail=""):
            if ok:
                passes.append(label)
                self.stdout.write(self.style.SUCCESS(f"  OK  {label}"))
            else:
                failures.append((label, detail))
                self.stdout.write(self.style.ERROR(f"  FAIL {label}: {detail}"))

        client = Client()

        # --- Health (no auth) ---
        r = client.get("/health/")
        check("health", r.status_code == 200, f"status={r.status_code}")

        # --- Login page ---
        r = client.get("/login/")
        check("login page", r.status_code == 200, f"status={r.status_code}")

        role_urls = {
            "owner1": [
                ("dashboard", reverse("dashboard")),
                ("owner_branches", reverse("owner_branches")),
                ("admin_modul", reverse("admin_modul")),
                ("mes_qc", reverse("mes_qc")),
                ("wms_inbound", reverse("wms_inbound")),
                ("outbound_so", reverse("outbound_so")),
                ("help_center", reverse("help_center")),
            ],
            "admin": [
                ("dashboard", reverse("dashboard")),
                ("admin_lokasi", reverse("admin_lokasi")),
                ("admin_sku", reverse("admin_sku")),
            ],
            "qc": [("mes_qc", reverse("mes_qc"))],
            "packing": [("mes_packing", reverse("mes_packing"))],
            "whoperatorowner1": [
                ("wms_inbound", reverse("wms_inbound")),
                ("wms_putaway", reverse("wms_putaway")),
            ],
            "logistics": [
                ("outbound_so", reverse("outbound_so")),
                ("outbound_pick", reverse("outbound_pick")),
            ],
            "auditor": [("portal_audit", reverse("portal_audit"))],
            "superadmin": [
                ("platform_tenant_list", reverse("platform_tenant_list")),
            ],
        }

        for username, pages in role_urls.items():
            c = Client()
            user = User.objects.filter(username=username).first()
            if not user:
                check(f"user {username} exists", False, "tidak ada di DB — jalankan seed_demo")
                continue
            logged = c.login(username=username, password=PASSWORD)
            check(f"login {username}", logged, "kredensial gagal")
            if not logged:
                continue
            for name, url in pages:
                r = c.get(url)
                ok = r.status_code == 200
                check(f"{username} → {name}", ok, f"status={r.status_code}")

        # --- Owner: switch cabang ---
        owner = User.objects.filter(username="owner1").first()
        if owner:
            c = Client()
            c.login(username="owner1", password=PASSWORD)
            tenants = list(Tenant.objects.filter(slug__startswith="o1-cab", is_active=True).order_by("slug")[:2])
            if len(tenants) >= 2:
                t2 = tenants[1]
                r = c.post(
                    reverse("switch_tenant"),
                    {"tenant_id": t2.pk, "next": "/"},
                    follow=True,
                )
                check("switch tenant", r.status_code == 200, f"status={r.status_code}")
                session_tenant = c.session.get("active_tenant_id")
                check("session cabang aktif", session_tenant == t2.pk, f"session={session_tenant}, expected={t2.pk}")
            else:
                check("switch tenant (data)", False, "kurang dari 2 cabang o1")

        # --- Warehouse scope: merged default ---
        tenant = Tenant.objects.filter(slug="o1-cab01").first()
        if tenant and owner:
            check(
                "cabang default gabung gudang",
                not tenant.fg_warehouse_scope_separated,
                "fg_warehouse_scope_separated harus False",
            )
            c = Client()
            c.login(username="owner1", password=PASSWORD)
            c.post(reverse("switch_tenant"), {"tenant_id": tenant.pk, "next": "/"})
            r = c.get("/")
            wh_count = Warehouse.objects.filter(tenant=tenant, warehouse_type="FG").count()
            has_wh_dropdown = "data-warehouse-switcher" in r.content.decode()
            if wh_count > 1:
                check(
                    "merged: no WH dropdown (multi FG)",
                    not has_wh_dropdown,
                    "dropdown gudang harus tersembunyi saat gabung",
                )
            else:
                check("merged: WH dropdown hidden", not has_wh_dropdown, "dropdown tetap tampil")

            # --- Separated mode toggle ---
            tenant.fg_warehouse_scope_separated = True
            tenant.save(update_fields=["fg_warehouse_scope_separated", "updated_at"])
            r = c.get("/")
            if wh_count > 1:
                has_wh = "data-warehouse-switcher" in r.content.decode()
                check("pisah: WH dropdown tampil", has_wh, "dropdown gudang harus tampil")
                fg = Warehouse.objects.filter(tenant=tenant, warehouse_type="FG").first()
                if fg:
                    r2 = c.post(
                        reverse("switch_warehouse"),
                        {"warehouse_id": str(fg.pk), "next": "/"},
                        follow=True,
                    )
                    check("switch warehouse FG", r2.status_code == 200, f"status={r2.status_code}")
                    check(
                        "session gudang aktif",
                        c.session.get("active_warehouse_id") == fg.pk,
                        f"session={c.session.get('active_warehouse_id')}",
                    )
            tenant.fg_warehouse_scope_separated = False
            tenant.save(update_fields=["fg_warehouse_scope_separated", "updated_at"])

        # --- Protected URL without login ---
        c = Client()
        r = c.get(reverse("mes_qc"))
        check("QC redirect jika anon", r.status_code in (302, 403), f"status={r.status_code}")

        self.stdout.write("")
        self.stdout.write(f"Lulus: {len(passes)} · Gagal: {len(failures)}")
        if failures:
            self.stdout.write(self.style.ERROR("Gagal:"))
            for label, detail in failures:
                self.stdout.write(f"  - {label}: {detail}")
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS("Semua smoke flow lulus."))
