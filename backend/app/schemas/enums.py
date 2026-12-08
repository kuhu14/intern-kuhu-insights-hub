from enum import StrEnum


class Region(StrEnum):
    EAST = "East"
    NORTH = "North"
    SOUTH = "South"
    WEST = "West"


class Channel(StrEnum):
    CHEMIST = "Chemist"
    GENERAL_TRADE = "General Trade"
    MODERN_TRADE = "Modern Trade"


class GroupBy(StrEnum):
    REGION = "region"
    STATE = "state"
    BRAND = "brand"
    SKU = "sku"
    CHANNEL = "channel"
    MONTH = "month"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


class SaleSortField(StrEnum):
    """Columns the sales list can be sorted by (the same names as SaleItem)."""

    INVOICE_DATE = "invoice_date"
    DISTRIBUTOR_NAME = "distributor_name"
    SKU_NAME = "sku_name"
    BRAND = "brand"
    CHANNEL = "channel"
    QTY = "qty"
    NET_VALUE = "net_value"
