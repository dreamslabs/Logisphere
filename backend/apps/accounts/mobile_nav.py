from django.urls import reverse

from apps.accounts.models import User


def _link(label, icon, url_name, active_names=None, icon_class=""):
    return {
        "type": "link",
        "label": label,
        "icon": icon,
        "icon_class": icon_class,
        "url": reverse(url_name),
        "url_names": active_names or [url_name],
    }


def _menu_button():
    return {"type": "menu", "label": "Menu", "icon": "☰"}


def get_mobile_nav_items(user, tenant=None):
    """Shortcut items for bottom navigation on mobile / PDA."""
    if not user or not user.is_authenticated:
        return []

    items = [_link("Beranda", "⌂", "dashboard")]

    role = user.role
    if user.is_superuser:
        role = User.Role.PLATFORM_ADMIN

    if role == User.Role.PLATFORM_ADMIN:
        items.extend([
            _link("Pabrik", "🏭", "platform_tenant_list", [
                "platform_tenant_list",
                "platform_tenant_create",
                "platform_tenant_detail",
            ]),
            _link("Billing", "Rp", "platform_billing", icon_class="nav-icon-rp"),
        ])
    elif role == User.Role.TENANT_OWNER:
        items.extend([
            _link("Cabang", "🏢", "owner_branches", ["owner_branches", "owner_branch_create", "owner_branch_detail"]),
            _link("Delegasi", "⇢", "owner_delegation"),
            _link("Tagihan", "Rp", "owner_billing", icon_class="nav-icon-rp"),
        ])
    elif role == User.Role.QC_OFFICER:
        items.append(_link("QC", "✓", "mes_qc"))
    elif role == User.Role.PACKING_OPERATOR:
        items.append(_link("Packing", "▦", "mes_packing"))
    elif role == User.Role.WAREHOUSE:
        items.extend([
            _link("Putaway", "⇢", "wms_putaway"),
            _link("Inquiry", "⌕", "wms_inquiry"),
        ])
        if tenant and tenant.module_inbound_enabled:
            items.insert(1, _link("Inbound", "↓", "wms_inbound"))
    elif role == User.Role.LOGISTICS:
        items.extend([
            _link("Picking", "☑", "outbound_pick"),
            _link("Load", "⛟", "outbound_load"),
            _link("Ship", "➜", "outbound_ship"),
        ])
    elif role == User.Role.AUDITOR:
        items.append(_link("Audit", "◉", "portal_audit"))
    elif role == User.Role.TENANT_ADMIN:
        items.extend([
            _link("SKU", "▤", "admin_sku"),
            _link("Lokasi", "⚙", "admin_lokasi"),
        ])

    # Max 4 shortcuts before Menu (5 total slots).
    items = items[:4]
    items.append(_menu_button())
    return items
