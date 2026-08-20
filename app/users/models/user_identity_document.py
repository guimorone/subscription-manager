from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models

from utils.fields import HashedEncryptedTextField
from utils.models import BaseModel
from utils.validators import (
    validate_ad_nrt,
    validate_al_nipt,
    validate_ar_cuit,
    validate_ar_dni,
    validate_at_vnr,
    validate_au_abn,
    validate_au_acn,
    validate_au_tfn,
    validate_az_voen,
    validate_be_btw,
    validate_be_nn,
    validate_be_ssn,
    validate_bg_egn,
    validate_bg_pnf,
    validate_bg_vat,
    validate_br_cnpj,
    validate_br_cpf,
    validate_by_unp,
    validate_ca_bc_phn,
    validate_ca_bn,
    validate_ca_sin,
    validate_ch_ssn,
    validate_ch_uid,
    validate_ch_vat,
    validate_cl_rut,
    validate_cn_ric,
    validate_cn_uscc,
    validate_co_nit,
    validate_cr_cpf,
    validate_cr_cpj,
    validate_cr_cr,
    validate_cu_ni,
    validate_cz_dic,
    validate_cz_rc,
    validate_de_idnr,
    validate_de_ustid,
    validate_dk_cpr,
    validate_dk_cvr,
    validate_do_cedula,
    validate_do_rnc,
    validate_ec_ci,
    validate_ec_ruc,
    validate_ee_isikukood,
    validate_ee_kmkr,
    validate_es_cif,
    validate_es_dni,
    validate_es_nie,
    validate_es_nif,
    validate_fi_alv,
    validate_fi_hetu,
    validate_fi_ytunnus,
    validate_fr_nir,
    validate_fr_siren,
    validate_fr_siret,
    validate_fr_tva,
    validate_gb_nhs,
    validate_gb_utr,
    validate_gb_vat,
    validate_gr_amka,
    validate_gr_fpa,
    validate_gt_nit,
    validate_hr_oib,
    validate_id_nik,
    validate_id_npwp,
    validate_ie_pps,
    validate_ie_vat,
    validate_il_company,
    validate_il_idnr,
    validate_in_aadhaar,
    validate_in_epic,
    validate_in_gstin,
    validate_in_pan,
    validate_in_vid,
    validate_is_kennitala,
    validate_is_vsk,
    validate_it_codice_fiscale,
    validate_it_piva,
    validate_mx_curp,
    validate_mx_rfc,
    validate_my_nric,
    validate_nl_bsn,
    validate_no_fodselsnummer,
    validate_no_mva,
    validate_no_orgnr,
    validate_nz_ird,
    validate_pe_cui,
    validate_pe_ruc,
    validate_pk_cnic,
    validate_pl_nip,
    validate_pl_pesel,
    validate_pl_regon,
    validate_pt_cc,
    validate_pt_nif,
    validate_py_ruc,
    validate_ro_cf,
    validate_ro_cnp,
    validate_ro_cui,
    validate_ru_inn,
    validate_ru_ogrn,
    validate_se_orgnr,
    validate_se_personnummer,
    validate_se_vat,
    validate_sk_dph,
    validate_sk_rc,
    validate_sv_nit,
    validate_th_pin,
    validate_th_tin,
    validate_tr_tcno,
    validate_tr_vkn,
    validate_ua_edrpou,
    validate_ua_rntrc,
    validate_us_ein,
    validate_us_itin,
    validate_us_ssn,
    validate_us_tin,
    validate_uy_rut,
    validate_ve_rif,
    validate_vn_mst,
    validate_za_id,
    validate_za_tin,
)

User = get_user_model()


class UserIdentityDocumentType(models.TextChoices):
    AD_NRT = "ad_nrt", "NRT (Andorra)"
    AL_NIPT = "al_nipt", "NIPT (Albania)"
    AR_CUIT = "ar_cuit", "CUIT (Argentina)"
    AR_DNI = "ar_dni", "DNI (Argentina)"
    AT_VNR = "at_vnr", "VNR (Austria)"
    AU_ABN = "au_abn", "ABN (Australia)"
    AU_ACN = "au_acn", "ACN (Australia)"
    AU_TFN = "au_tfn", "TFN (Australia)"
    AZ_VOEN = "az_voen", "VÖEN (Azerbaijan)"
    BE_BTW = "be_btw", "BTW (Belgium)"
    BE_NN = "be_nn", "NN (Belgium)"
    BE_SSN = "be_ssn", "SSN (Belgium)"
    BG_EGN = "bg_egn", "EGN (Bulgaria)"
    BG_PNF = "bg_pnf", "PNF (Bulgaria)"
    BG_VAT = "bg_vat", "VAT (Bulgaria)"
    BR_CNPJ = "br_cnpj", "CNPJ (Brazil)"
    BR_CPF = "br_cpf", "CPF (Brazil)"
    BY_UNP = "by_unp", "UNP (Belarus)"
    CA_BC_PHN = "ca_bc_phn", "BC PHN (Canada)"
    CA_BN = "ca_bn", "BN (Canada)"
    CA_SIN = "ca_sin", "SIN (Canada)"
    CH_SSN = "ch_ssn", "SSN (Switzerland)"
    CH_UID = "ch_uid", "UID (Switzerland)"
    CH_VAT = "ch_vat", "VAT (Switzerland)"
    CL_RUT = "cl_rut", "RUT (Chile)"
    CN_RIC = "cn_ric", "RIC (China)"
    CN_USCC = "cn_uscc", "USCC (China)"
    CO_NIT = "co_nit", "NIT (Colombia)"
    CR_CPF = "cr_cpf", "CPF (Costa Rica)"
    CR_CPJ = "cr_cpj", "CPJ (Costa Rica)"
    CR_CR = "cr_cr", "CR (Costa Rica)"
    CU_NI = "cu_ni", "NI (Cuba)"
    CZ_DIC = "cz_dic", "DIČ (Czech Republic)"
    CZ_RC = "cz_rc", "RČ (Czech Republic)"
    DE_IDNR = "de_idnr", "IdNr (Germany)"
    DE_USTID = "de_ustid", "Ust ID Nr. (Germany)"
    DK_CPR = "dk_cpr", "CPR (Denmark)"
    DK_CVR = "dk_cvr", "CVR (Denmark)"
    DO_CEDULA = "do_cedula", "Cedula (Dominican Republic)"
    DO_RNC = "do_rnc", "RNC (Dominican Republic)"
    EC_CI = "ec_ci", "CI (Ecuador)"
    EC_RUC = "ec_ruc", "RUC (Ecuador)"
    EE_ISIKUKOOD = "ee_isikukood", "Isikukood (Estonia)"
    EE_KMKR = "ee_kmkr", "KMKR (Estonia)"
    ES_CIF = "es_cif", "CIF (Spain)"
    ES_DNI = "es_dni", "DNI (Spain)"
    ES_NIE = "es_nie", "NIE (Spain)"
    ES_NIF = "es_nif", "NIF (Spain)"
    FI_ALV = "fi_alv", "ALV (Finland)"
    FI_HETU = "fi_hetu", "HETU (Finland)"
    FI_YTUNNUS = "fi_ytunnus", "Y-tunnus (Finland)"
    FR_NIR = "fr_nir", "NIR (France)"
    FR_SIREN = "fr_siren", "SIREN (France)"
    FR_SIRET = "fr_siret", "SIRET (France)"
    FR_TVA = "fr_tva", "TVA (France)"
    GB_NHS = "gb_nhs", "NHS (United Kingdom)"
    GB_UTR = "gb_utr", "UTR (United Kingdom)"
    GB_VAT = "gb_vat", "VAT (United Kingdom)"
    GR_AMKA = "gr_amka", "AMKA (Greece)"
    GR_FPA = "gr_fpa", "FPA (Greece)"
    GT_NIT = "gt_nit", "NIT (Guatemala)"
    HR_OIB = "hr_oib", "OIB (Croatia)"
    ID_NIK = "id_nik", "NIK (Indonesia)"
    ID_NPWP = "id_npwp", "NPWP (Indonesia)"
    IE_PPS = "ie_pps", "PPS (Ireland)"
    IE_VAT = "ie_vat", "VAT (Ireland)"
    IL_COMPANY = "il_company", "Company Number (Israel)"
    IL_IDNR = "il_idnr", "Identity Number (Israel)"
    IN_AADHAAR = "in_aadhaar", "Aadhaar (India)"
    IN_EPIC = "in_epic", "EPIC (India)"
    IN_GSTIN = "in_gstin", "GSTIN (India)"
    IN_PAN = "in_pan", "PAN (India)"
    IN_VID = "in_vid", "VID (India)"
    IS_KENNITALA = "is_kennitala", "Kennitala (Iceland)"
    IS_VSK = "is_vsk", "VSK (Iceland)"
    IT_CODICE_FISCALE = "it_codice_fiscale", "Codice Fiscale (Italy)"
    IT_PIVA = "it_piva", "Partita IVA (Italy)"
    MX_CURP = "mx_curp", "CURP (Mexico)"
    MX_RFC = "mx_rfc", "RFC (Mexico)"
    MY_NRIC = "my_nric", "NRIC (Malaysia)"
    NL_BSN = "nl_bsn", "BSN (Netherlands)"
    NO_FODSELSNUMMER = "no_fodselsnummer", "Fødselsnummer (Norway)"
    NO_MVA = "no_mva", "MVA (Norway)"
    NO_ORGNR = "no_orgnr", "Orgnr (Norway)"
    NZ_IRD = "nz_ird", "IRD (New Zealand)"
    OTHER = "other", "Other"
    PE_CUI = "pe_cui", "CUI (Peru)"
    PE_RUC = "pe_ruc", "RUC (Peru)"
    PK_CNIC = "pk_cnic", "CNIC (Pakistan)"
    PL_NIP = "pl_nip", "NIP (Poland)"
    PL_PESEL = "pl_pesel", "PESEL (Poland)"
    PL_REGON = "pl_regon", "REGON (Poland)"
    PT_CC = "pt_cc", "CC (Portugal)"
    PT_NIF = "pt_nif", "NIF (Portugal)"
    PY_RUC = "py_ruc", "RUC (Paraguay)"
    RO_CF = "ro_cf", "CF (Romania)"
    RO_CNP = "ro_cnp", "CNP (Romania)"
    RO_CUI = "ro_cui", "CUI (Romania)"
    RU_INN = "ru_inn", "ИНН (Russia)"
    RU_OGRN = "ru_ogrn", "ОГРН (Russia)"
    SE_ORGNR = "se_orgnr", "Orgnr (Sweden)"
    SE_PERSONNUMMER = "se_personnummer", "Personnummer (Sweden)"
    SE_VAT = "se_vat", "VAT (Sweden)"
    SK_DPH = "sk_dph", "IČ DPH (Slovakia)"
    SK_RC = "sk_rc", "RČ (Slovakia)"
    SV_NIT = "sv_nit", "NIT (El Salvador)"
    TH_PIN = "th_pin", "PIN (Thailand)"
    TH_TIN = "th_tin", "TIN (Thailand)"
    TR_TCNO = "tr_tcno", "T.C. Kimlik No. (Turkey)"
    TR_VKN = "tr_vkn", "VKN (Turkey)"
    UA_EDRPOU = "ua_edrpou", "ЄДРПОУ (Ukraine)"
    UA_RNTRC = "ua_rntrc", "РНОКПП (Ukraine)"
    US_EIN = "us_ein", "EIN (United States)"
    US_ITIN = "us_itin", "ITIN (United States)"
    US_SSN = "us_ssn", "SSN (United States)"
    US_TIN = "us_tin", "TIN (United States)"
    UY_RUT = "uy_rut", "RUT (Uruguay)"
    VE_RIF = "ve_rif", "RIF (Venezuela)"
    VN_MST = "vn_mst", "MST (Vietnam)"
    ZA_ID = "za_id", "ID (South Africa)"
    ZA_TIN = "za_tin", "TIN (South Africa)"


class UserIdentityDocument(BaseModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="identity_documents", db_index=True, verbose_name="User"
    )
    kind = models.CharField(max_length=100, choices=UserIdentityDocumentType.choices, db_index=True, verbose_name="Kind")
    identity_code = HashedEncryptedTextField(
        hash_field="hashed_code", indexed_field="indexed_code", hash_field_unique=True, verbose_name="Identity Code"
    )

    class Meta:
        verbose_name = "User Identity Document"
        verbose_name_plural = "User Identity Documents"
        db_table = "users_user_identity_document"
        unique_together: ClassVar[list[list[str]]] = [["user", "kind"]]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} - {self.user}"

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def clean(self) -> None:
        super().clean()
        if self.identity_code:
            self.identity_code = self._validate_identity_code(self.identity_code)

    @classmethod
    async def does_identity_code_exist(cls, identity_code: str) -> bool:
        return await cls.objects.filter(hashed_code=identity_code).aexists()

    def _validate_identity_code(self, value: str) -> str:
        if not value:
            raise ValidationError("Identity code cannot be empty")

        cleaned_identity_code = "".join(filter(str.isdigit, value))
        if not cleaned_identity_code:
            raise ValidationError("Identity code must contain at least one digit")

        validators = {
            UserIdentityDocumentType.AD_NRT: validate_ad_nrt,
            UserIdentityDocumentType.AL_NIPT: validate_al_nipt,
            UserIdentityDocumentType.AR_CUIT: validate_ar_cuit,
            UserIdentityDocumentType.AR_DNI: validate_ar_dni,
            UserIdentityDocumentType.AT_VNR: validate_at_vnr,
            UserIdentityDocumentType.AU_ABN: validate_au_abn,
            UserIdentityDocumentType.AU_ACN: validate_au_acn,
            UserIdentityDocumentType.AU_TFN: validate_au_tfn,
            UserIdentityDocumentType.AZ_VOEN: validate_az_voen,
            UserIdentityDocumentType.BE_BTW: validate_be_btw,
            UserIdentityDocumentType.BE_NN: validate_be_nn,
            UserIdentityDocumentType.BE_SSN: validate_be_ssn,
            UserIdentityDocumentType.BG_EGN: validate_bg_egn,
            UserIdentityDocumentType.BG_PNF: validate_bg_pnf,
            UserIdentityDocumentType.BG_VAT: validate_bg_vat,
            UserIdentityDocumentType.BR_CNPJ: validate_br_cnpj,
            UserIdentityDocumentType.BR_CPF: validate_br_cpf,
            UserIdentityDocumentType.BY_UNP: validate_by_unp,
            UserIdentityDocumentType.CA_BC_PHN: validate_ca_bc_phn,
            UserIdentityDocumentType.CA_BN: validate_ca_bn,
            UserIdentityDocumentType.CA_SIN: validate_ca_sin,
            UserIdentityDocumentType.CH_SSN: validate_ch_ssn,
            UserIdentityDocumentType.CH_UID: validate_ch_uid,
            UserIdentityDocumentType.CH_VAT: validate_ch_vat,
            UserIdentityDocumentType.CL_RUT: validate_cl_rut,
            UserIdentityDocumentType.CN_RIC: validate_cn_ric,
            UserIdentityDocumentType.CN_USCC: validate_cn_uscc,
            UserIdentityDocumentType.CO_NIT: validate_co_nit,
            UserIdentityDocumentType.CR_CPF: validate_cr_cpf,
            UserIdentityDocumentType.CR_CPJ: validate_cr_cpj,
            UserIdentityDocumentType.CR_CR: validate_cr_cr,
            UserIdentityDocumentType.CU_NI: validate_cu_ni,
            UserIdentityDocumentType.CZ_DIC: validate_cz_dic,
            UserIdentityDocumentType.CZ_RC: validate_cz_rc,
            UserIdentityDocumentType.DE_IDNR: validate_de_idnr,
            UserIdentityDocumentType.DE_USTID: validate_de_ustid,
            UserIdentityDocumentType.DK_CPR: validate_dk_cpr,
            UserIdentityDocumentType.DK_CVR: validate_dk_cvr,
            UserIdentityDocumentType.DO_CEDULA: validate_do_cedula,
            UserIdentityDocumentType.DO_RNC: validate_do_rnc,
            UserIdentityDocumentType.EC_CI: validate_ec_ci,
            UserIdentityDocumentType.EC_RUC: validate_ec_ruc,
            UserIdentityDocumentType.EE_ISIKUKOOD: validate_ee_isikukood,
            UserIdentityDocumentType.EE_KMKR: validate_ee_kmkr,
            UserIdentityDocumentType.ES_CIF: validate_es_cif,
            UserIdentityDocumentType.ES_DNI: validate_es_dni,
            UserIdentityDocumentType.ES_NIE: validate_es_nie,
            UserIdentityDocumentType.ES_NIF: validate_es_nif,
            UserIdentityDocumentType.FI_ALV: validate_fi_alv,
            UserIdentityDocumentType.FI_HETU: validate_fi_hetu,
            UserIdentityDocumentType.FI_YTUNNUS: validate_fi_ytunnus,
            UserIdentityDocumentType.FR_NIR: validate_fr_nir,
            UserIdentityDocumentType.FR_SIREN: validate_fr_siren,
            UserIdentityDocumentType.FR_SIRET: validate_fr_siret,
            UserIdentityDocumentType.FR_TVA: validate_fr_tva,
            UserIdentityDocumentType.GB_NHS: validate_gb_nhs,
            UserIdentityDocumentType.GB_UTR: validate_gb_utr,
            UserIdentityDocumentType.GB_VAT: validate_gb_vat,
            UserIdentityDocumentType.GR_AMKA: validate_gr_amka,
            UserIdentityDocumentType.GR_FPA: validate_gr_fpa,
            UserIdentityDocumentType.GT_NIT: validate_gt_nit,
            UserIdentityDocumentType.HR_OIB: validate_hr_oib,
            UserIdentityDocumentType.ID_NIK: validate_id_nik,
            UserIdentityDocumentType.ID_NPWP: validate_id_npwp,
            UserIdentityDocumentType.IE_PPS: validate_ie_pps,
            UserIdentityDocumentType.IE_VAT: validate_ie_vat,
            UserIdentityDocumentType.IL_COMPANY: validate_il_company,
            UserIdentityDocumentType.IL_IDNR: validate_il_idnr,
            UserIdentityDocumentType.IN_AADHAAR: validate_in_aadhaar,
            UserIdentityDocumentType.IN_EPIC: validate_in_epic,
            UserIdentityDocumentType.IN_GSTIN: validate_in_gstin,
            UserIdentityDocumentType.IN_PAN: validate_in_pan,
            UserIdentityDocumentType.IN_VID: validate_in_vid,
            UserIdentityDocumentType.IS_KENNITALA: validate_is_kennitala,
            UserIdentityDocumentType.IS_VSK: validate_is_vsk,
            UserIdentityDocumentType.IT_CODICE_FISCALE: validate_it_codice_fiscale,
            UserIdentityDocumentType.IT_PIVA: validate_it_piva,
            UserIdentityDocumentType.MX_CURP: validate_mx_curp,
            UserIdentityDocumentType.MX_RFC: validate_mx_rfc,
            UserIdentityDocumentType.MY_NRIC: validate_my_nric,
            UserIdentityDocumentType.NL_BSN: validate_nl_bsn,
            UserIdentityDocumentType.NO_FODSELSNUMMER: validate_no_fodselsnummer,
            UserIdentityDocumentType.NO_MVA: validate_no_mva,
            UserIdentityDocumentType.NO_ORGNR: validate_no_orgnr,
            UserIdentityDocumentType.NZ_IRD: validate_nz_ird,
            UserIdentityDocumentType.PE_CUI: validate_pe_cui,
            UserIdentityDocumentType.PE_RUC: validate_pe_ruc,
            UserIdentityDocumentType.PK_CNIC: validate_pk_cnic,
            UserIdentityDocumentType.PL_NIP: validate_pl_nip,
            UserIdentityDocumentType.PL_PESEL: validate_pl_pesel,
            UserIdentityDocumentType.PL_REGON: validate_pl_regon,
            UserIdentityDocumentType.PT_CC: validate_pt_cc,
            UserIdentityDocumentType.PT_NIF: validate_pt_nif,
            UserIdentityDocumentType.PY_RUC: validate_py_ruc,
            UserIdentityDocumentType.RO_CF: validate_ro_cf,
            UserIdentityDocumentType.RO_CNP: validate_ro_cnp,
            UserIdentityDocumentType.RO_CUI: validate_ro_cui,
            UserIdentityDocumentType.RU_INN: validate_ru_inn,
            UserIdentityDocumentType.RU_OGRN: validate_ru_ogrn,
            UserIdentityDocumentType.SE_ORGNR: validate_se_orgnr,
            UserIdentityDocumentType.SE_PERSONNUMMER: validate_se_personnummer,
            UserIdentityDocumentType.SE_VAT: validate_se_vat,
            UserIdentityDocumentType.SK_DPH: validate_sk_dph,
            UserIdentityDocumentType.SK_RC: validate_sk_rc,
            UserIdentityDocumentType.SV_NIT: validate_sv_nit,
            UserIdentityDocumentType.TH_PIN: validate_th_pin,
            UserIdentityDocumentType.TH_TIN: validate_th_tin,
            UserIdentityDocumentType.TR_TCNO: validate_tr_tcno,
            UserIdentityDocumentType.TR_VKN: validate_tr_vkn,
            UserIdentityDocumentType.UA_EDRPOU: validate_ua_edrpou,
            UserIdentityDocumentType.UA_RNTRC: validate_ua_rntrc,
            UserIdentityDocumentType.US_EIN: validate_us_ein,
            UserIdentityDocumentType.US_ITIN: validate_us_itin,
            UserIdentityDocumentType.US_SSN: validate_us_ssn,
            UserIdentityDocumentType.US_TIN: validate_us_tin,
            UserIdentityDocumentType.UY_RUT: validate_uy_rut,
            UserIdentityDocumentType.VE_RIF: validate_ve_rif,
            UserIdentityDocumentType.VN_MST: validate_vn_mst,
            UserIdentityDocumentType.ZA_ID: validate_za_id,
            UserIdentityDocumentType.ZA_TIN: validate_za_tin,
        }

        if validator := validators.get(self.kind):
            validator(cleaned_identity_code)

        return cleaned_identity_code
