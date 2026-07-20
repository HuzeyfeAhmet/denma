from enum import StrEnum


class RoleName(StrEnum):
    """Sistem geneli sabit rol adlari (Faz 6 seed data). Bu, projenin
    guvenlik-kritik rol karsilastirmalarinin (super_admin istisnasi,
    ASSIGNABLE_ROLES_BY_ADMIN kismiti vb.) elle kopyalanmis string literal'lar
    yerine tek bir merkezi kaynaktan gelmesini saglar.

    NOT: Bu kapali bir kumedir ("YAGNI" karari, bkz. ADR-016 "Firma Bazli
    Ozel Rol"). Firma bazli ozel rol ihtiyaci ileride gerçek bir talep olarak
    dogarsa, bu enum'un rol dogrulamasindaki kullanimlari (orn.
    _get_role_by_name) veritabanina karsi acik string dogrulamaya geri
    donusturulmelidir.
    """

    SUPER_ADMIN = "super_admin"
    FIRMA_ADMINI = "firma_admini"
    OPERATOR = "operator"
    TESLIMATCI = "teslimatci"
