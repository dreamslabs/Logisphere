"""Registry fitur modul — toggle per cabang (grup + sub-fitur)."""

from functools import wraps

from django.conf import settings
from django.core.exceptions import PermissionDenied

# Grup modul: matikan grup = semua isi nonaktif; isi bisa dimatikan satu per satu.
FEATURE_GROUPS = [
    {
        "key": "mes",
        "label": "MES",
        "help": "Manufaktur — pelinting, QC, packing.",
        "features": [
            {
                "key": "mes_qc",
                "label": "Pelinting + QC",
                "help": "Input batch hasil pelinting dan QC.",
                "url_names": ["mes_qc"],
            },
            {
                "key": "mes_packing",
                "label": "Packing + QR",
                "help": "Packing barang jadi dan generate QR bal.",
                "url_names": ["mes_packing"],
            },
            {
                "key": "mes_rm_consumption",
                "label": "Tampilkan issue RM di batch QC",
                "help": "Rantai hulu → produksi di halaman QC.",
            },
            {
                "key": "mes_quarantine",
                "label": "Karantina unit produksi",
                "help": "Hold / release unit FG di karantina.",
                "url_names": ["wms_quarantine"],
            },
        ],
    },
    {
        "key": "wms",
        "label": "WMS",
        "help": "Warehouse — inbound FG, putaway, inquiry.",
        "features": [
            {
                "key": "inbound_fg",
                "label": "Inbound FG (produksi → gudang)",
                "help": "Receive barang jadi dari produksi.",
                "module_field": "module_inbound_enabled",
                "url_names": ["wms_inbound"],
            },
            {
                "key": "wms_putaway",
                "label": "Putaway",
                "help": "Penempatan stok ke lokasi.",
                "url_names": ["wms_putaway"],
            },
            {
                "key": "wms_inquiry",
                "label": "Inquiry QR",
                "help": "Cari dan lacak unit QR.",
                "url_names": ["wms_inquiry"],
            },
            {
                "key": "wms_stock_opname",
                "label": "Stock opname / adjustment",
                "help": "Penyesuaian stok manual.",
                "url_names": ["wms_stock_opname"],
            },
            {
                "key": "wms_rm_inventory_view",
                "label": "Inventori bahan baku (RM)",
                "help": "Lihat lot RM di gudang.",
                "url_names": ["wms_rm_inventory"],
            },
        ],
    },
    {
        "key": "policy",
        "label": "Kebijakan gudang",
        "help": "Aturan ketat — matikan jika flow bisnis sederhana.",
        "features": [
            {
                "key": "fifo_enforcement",
                "label": "Enforce FIFO pada alokasi outbound",
                "help": "Alokasi bal tertua dulu (jika FIFO tenant aktif).",
            },
            {
                "key": "putaway_enforcement",
                "label": "Wajib putaway sebelum outbound",
                "help": "Hanya bal dengan lokasi rak yang bisa dialokasi.",
            },
            {
                "key": "fefo_enforcement",
                "label": "FEFO (batch produksi tertua)",
                "help": "Alokasi bal urut batch produksi tertua (lebih ketat dari FIFO unit).",
            },
            {
                "key": "mes_packing_realistic",
                "label": "Agregasi packing realistis",
                "help": "Banyak bungkus/slop per bal (bukan 1:1:1).",
            },
        ],
    },
    {
        "key": "outbound",
        "label": "Outbound",
        "help": "Sales order, picking, load, confirm ship.",
        "features": [
            {
                "key": "outbound_so",
                "label": "SO / DO",
                "help": "Sales order dan delivery order.",
                "url_names": ["outbound_so"],
            },
            {
                "key": "outbound_pick",
                "label": "Picking",
                "help": "Picking barang untuk DO.",
                "url_names": ["outbound_pick"],
            },
            {
                "key": "outbound_load",
                "label": "Load Scan",
                "help": "Scan muat ke kendaraan.",
                "url_names": ["outbound_load"],
            },
            {
                "key": "outbound_ship",
                "label": "Confirm Ship",
                "help": "Konfirmasi pengiriman.",
                "url_names": ["outbound_ship"],
            },
            {
                "key": "outbound_pod",
                "label": "Proof of Delivery (POD)",
                "help": "Konfirmasi terima di customer.",
                "url_names": ["outbound_pod"],
            },
            {
                "key": "outbound_return",
                "label": "Retur / RMA",
                "help": "Barang kembali dari customer.",
                "url_names": ["outbound_return"],
            },
            {
                "key": "outbound_wave",
                "label": "Wave picking",
                "help": "Daftar pick gabungan multi-DO.",
                "url_names": ["outbound_wave"],
            },
        ],
    },
    {
        "key": "finance",
        "label": "Keuangan & notifikasi",
        "help": "Ringkasan HPP/stok dan alert operasional.",
        "features": [
            {
                "key": "finance_summary",
                "label": "Ringkasan HPP & revenue",
                "help": "Nilai stok FG dan estimasi pendapatan.",
                "url_names": ["finance_summary"],
            },
            {
                "key": "ops_notifications",
                "label": "Notifikasi operasional",
                "help": "Variance, stok rendah, alert gudang.",
                "url_names": ["ops_notifications"],
            },
        ],
    },
    {
        "key": "owner_tools",
        "label": "Owner cabang",
        "help": "Fitur manajemen cabang oleh owner.",
        "features": [
            {
                "key": "owner_branch_archive",
                "label": "Arsip / nonaktifkan cabang",
                "help": "Owner bisa mematikan cabang dari UI.",
            },
        ],
    },
    {
        "key": "procurement",
        "label": "Procurement",
        "help": "PO, ASN, permintaan bahan dari owner.",
        "module_field": "module_procurement_enabled",
        "global_key": "procurement",
        "features": [
            {
                "key": "procurement_po",
                "label": "PO / ASN",
                "help": "Purchase order dan advance shipping notice.",
                "url_names": ["procurement_po_list"],
            },
            {
                "key": "procurement_request",
                "label": "Permintaan bahan",
                "help": "Permintaan bahan baku ke owner.",
                "url_names": ["procurement_request_list", "procurement_request_create"],
            },
            {
                "key": "procurement_material",
                "label": "Master bahan",
                "help": "Katalog bahan baku procurement.",
                "url_names": ["procurement_material_list"],
            },
        ],
    },
    {
        "key": "inbound_rm",
        "label": "Inbound RM",
        "help": "Terima bahan baku ke gudang RM.",
        "module_field": "module_inbound_rm_enabled",
        "global_key": "inbound_rm",
        "features": [
            {
                "key": "inbound_rm",
                "label": "GRN bahan baku + variance",
                "help": "Good receipt, variance, karantina.",
                "url_names": ["inbound_rm_list"],
            },
        ],
    },
    {
        "key": "label_inbound",
        "label": "Inbound pita cukai",
        "help": "Terima label regulasi resmi.",
        "module_field": "module_label_inbound_enabled",
        "global_key": "label_inbound",
        "features": [
            {
                "key": "label_inbound",
                "label": "Terima pita Bea Cukai",
                "help": "Inbound pita cukai resmi.",
                "url_names": ["label_inbound_list"],
            },
        ],
    },
    {
        "key": "material_issue",
        "label": "Material issue",
        "help": "Issue bahan baku ke produksi.",
        "module_field": "module_material_issue_enabled",
        "global_key": "material_issue",
        "features": [
            {
                "key": "material_issue",
                "label": "Issue ke batch QC",
                "help": "Kurangi stok RM ke lini produksi.",
                "url_names": ["material_issue_list"],
            },
        ],
    },
]

FEATURE_BY_KEY = {}
URL_NAME_TO_FEATURE = {}
SUPPLY_MODULE_KEYS = ("procurement", "inbound_rm", "label_inbound", "material_issue")

for group in FEATURE_GROUPS:
    for feat in group["features"]:
        FEATURE_BY_KEY[feat["key"]] = {"group": group, "feature": feat}
        for url_name in feat.get("url_names", []):
            URL_NAME_TO_FEATURE[url_name] = feat["key"]

MODULE_TOGGLE_FIELDS = [
    g["module_field"]
    for g in FEATURE_GROUPS
    if g.get("module_field")
]
# Legacy alias untuk inbound_fg
MODULE_TOGGLE_FIELDS = list(
    dict.fromkeys(
        MODULE_TOGGLE_FIELDS + ["module_inbound_enabled"]
    )
)


def _flags(tenant) -> dict:
    if tenant is None:
        return {}
    return dict(tenant.feature_flags or {})


def _flag_enabled(flags: dict, key: str) -> bool:
    return flags.get(key, True) is not False


def global_supply_enabled(global_key: str) -> bool:
    mods = getattr(settings, "LOGISPHERE_MODULES", {})
    return mods.get(global_key, True)


def group_module_field_enabled(tenant, group: dict) -> bool:
    field = group.get("module_field")
    if field:
        return bool(getattr(tenant, field, True))
    return _flag_enabled(_flags(tenant), group["key"])


def tenant_feature_enabled(tenant, feature_key: str) -> bool:
    if tenant is None:
        return False
    meta = FEATURE_BY_KEY.get(feature_key)
    if not meta:
        return True
    group = meta["group"]
    feat = meta["feature"]

    global_key = group.get("global_key")
    if global_key and not global_supply_enabled(global_key):
        return False

    if not group_module_field_enabled(tenant, group):
        return False

    flags = _flags(tenant)
    if not _flag_enabled(flags, group["key"]):
        return False

    feat_field = feat.get("module_field")
    if feat_field and not bool(getattr(tenant, feat_field, True)):
        return False

    return _flag_enabled(flags, feature_key)


def tenant_group_enabled(tenant, group_key: str) -> bool:
    for group in FEATURE_GROUPS:
        if group["key"] == group_key:
            if not group_module_field_enabled(tenant, group):
                return False
            return _flag_enabled(_flags(tenant), group_key)
    return True


def any_feature_in_group_enabled(tenant, group_key: str) -> bool:
    for group in FEATURE_GROUPS:
        if group["key"] != group_key:
            continue
        if not tenant_group_enabled(tenant, group_key):
            return False
        return any(tenant_feature_enabled(tenant, f["key"]) for f in group["features"])
    return False


def any_supply_feature_enabled(tenant) -> bool:
    return any(
        tenant_feature_enabled(tenant, f["key"])
        for g in FEATURE_GROUPS
        if g.get("global_key")
        for f in g["features"]
    )


def apply_feature_flags(tenant, flags: dict) -> None:
    """Simpan override: hanya simpan key yang dimatikan (False)."""
    cleaned = {}
    for key, value in flags.items():
        if value is False:
            cleaned[key] = False
    tenant.feature_flags = cleaned


def set_group_enabled(tenant, group: dict, enabled: bool) -> None:
    field = group.get("module_field")
    if field:
        setattr(tenant, field, enabled)
    flags = _flags(tenant)
    if enabled:
        flags.pop(group["key"], None)
    else:
        flags[group["key"]] = False
    apply_feature_flags(tenant, flags)


def set_feature_enabled(tenant, feature_key: str, enabled: bool) -> None:
    flags = _flags(tenant)
    if enabled:
        flags.pop(feature_key, None)
    else:
        flags[feature_key] = False
    apply_feature_flags(tenant, flags)


def feature_required(feature_key: str):
    meta = FEATURE_BY_KEY.get(feature_key)
    label = meta["feature"]["label"] if meta else feature_key

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return view_func(request, *args, **kwargs)
            from apps.tenants.middleware import get_request_tenant

            tenant = get_request_tenant(request)
            if not tenant_feature_enabled(tenant, feature_key):
                raise PermissionDenied(f"Fitur {label} tidak aktif untuk cabang ini.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def url_name_feature_enabled(tenant, url_name: str) -> bool:
    key = URL_NAME_TO_FEATURE.get(url_name)
    if key:
        return tenant_feature_enabled(tenant, key)
    return True
