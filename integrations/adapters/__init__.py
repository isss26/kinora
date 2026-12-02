from . import kayhon, premier_zal, vatan, zakat

ADAPTERS = {
    premier_zal.Adapter.slug: premier_zal.Adapter,
    kayhon.Adapter.slug: kayhon.Adapter,
    vatan.Adapter.slug: vatan.Adapter,
    zakat.Adapter.slug: zakat.Adapter,
}
