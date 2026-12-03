from decimal import Decimal, ROUND_HALF_UP

def calculate_price(base_price, quantity, width_cm=5, height_cm=5, material='Standard'):
    """Transparent configurable demo formula. Business rates must be approved in admin before live use."""
    base=Decimal(str(base_price)); qty=max(1,int(quantity)); width=max(Decimal('0.1'),Decimal(str(width_cm))); height=max(Decimal('0.1'),Decimal(str(height_cm)))
    area_factor=(width*height)/Decimal('25')
    material_factor={'standard':Decimal('1.00'),'vinyl':Decimal('1.20'),'premium':Decimal('1.50'),'acrylic':Decimal('1.80'),'wood':Decimal('1.35')}.get(str(material).lower(),Decimal('1.00'))
    raw_unit=base*area_factor*material_factor
    discount=Decimal('0')
    if qty>=1000: discount=Decimal('20')
    elif qty>=500: discount=Decimal('10')
    elif qty>=100: discount=Decimal('5')
    unit=(raw_unit*(1-discount/100)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    subtotal=(unit*qty).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    tax=(subtotal*Decimal('.18')).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    return {'unit_price':unit,'discount_percent':discount,'subtotal':subtotal,'tax_amount':tax,'total':subtotal+tax}
