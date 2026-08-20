from collections.abc import Callable
from types import ModuleType

from django.core.exceptions import ValidationError
from stdnum.ad import nrt
from stdnum.al import nipt
from stdnum.ar import cuit, dni as ar_dni
from stdnum.at import vnr
from stdnum.au import abn, acn, tfn
from stdnum.az import voen
from stdnum.be import nn, ssn as be_ssn, vat as btw
from stdnum.bg import egn, pnf, vat as bg_vat
from stdnum.br import cnpj, cpf
from stdnum.by import unp
from stdnum.ca import bc_phn, bn, sin
from stdnum.ch import ssn as ch_ssn, uid as ch_uid, vat as ch_vat
from stdnum.cl import rut
from stdnum.cn import ric, uscc
from stdnum.co import nit as co_nit
from stdnum.cr import cpf as cr_cpf, cpj, cr
from stdnum.cu import ni
from stdnum.cz import dic, rc
from stdnum.de import idnr as de_idnr, vat as ustid
from stdnum.dk import cpr, cvr
from stdnum.do import cedula, rnc
from stdnum.ec import ci, ruc as ec_ruc
from stdnum.ee import ik as isikukood, kmkr
from stdnum.es import cif, dni, nie, nif as es_nif
from stdnum.fi import alv, hetu, ytunnus
from stdnum.fr import nir, siren, siret, tva as fr_tva
from stdnum.gb import nhs, utr, vat as gb_vat
from stdnum.gr import amka, vat as fpa
from stdnum.gt import nit as gt_nit
from stdnum.hr import oib
from stdnum.id import nik, npwp
from stdnum.ie import pps, vat as ie_vat
from stdnum.il import hp as il_company, idnr as il_idnr
from stdnum.in_ import aadhaar, epic, gstin, pan, vid
from stdnum.is_ import kennitala, vsk
from stdnum.it import codicefiscale, iva as piva
from stdnum.mx import curp, rfc
from stdnum.my import nric
from stdnum.nl import bsn
from stdnum.no import fodselsnummer, mva, orgnr
from stdnum.nz import ird
from stdnum.pe import cui, ruc as pe_ruc
from stdnum.pk import cnic
from stdnum.pl import nip, pesel, regon
from stdnum.pt import cc, nif as pt_nif
from stdnum.py import ruc as py_ruc
from stdnum.ro import cf, cnp, cui as ro_cui
from stdnum.ru import inn, ogrn
from stdnum.se import orgnr as se_orgnr, personnummer, vat as se_vat
from stdnum.sk import dph, rc as sk_rc
from stdnum.sv import nit as sv_nit
from stdnum.th import pin as th_pin, tin as th_tin
from stdnum.tr import tckimlik, vkn
from stdnum.ua import edrpou, rntrc
from stdnum.us import ein, itin, ssn, tin as us_tin
from stdnum.uy import rut as uy_rut
from stdnum.ve import rif
from stdnum.vn import mst
from stdnum.za import idnr as za_id, tin as za_tin


def _create_validator(validator_module: ModuleType, error_message: str) -> Callable[[str], None]:
    def validate(value: str) -> None:
        try:
            validator_module.validate(value)
        except Exception as e:
            raise ValidationError(error_message) from e

    return validate


validate_ad_nrt = _create_validator(nrt, "Invalid NRT")
validate_al_nipt = _create_validator(nipt, "Invalid NIPT")
validate_ar_cuit = _create_validator(cuit, "Invalid CUIT")
validate_ar_dni = _create_validator(ar_dni, "Invalid DNI (Argentina)")
validate_at_vnr = _create_validator(vnr, "Invalid VNR")
validate_au_abn = _create_validator(abn, "Invalid ABN")
validate_au_acn = _create_validator(acn, "Invalid ACN")
validate_au_tfn = _create_validator(tfn, "Invalid TFN")
validate_az_voen = _create_validator(voen, "Invalid VÖEN")
validate_be_btw = _create_validator(btw, "Invalid BTW")
validate_be_nn = _create_validator(nn, "Invalid NN")
validate_be_ssn = _create_validator(be_ssn, "Invalid SSN (Belgium)")
validate_bg_egn = _create_validator(egn, "Invalid EGN")
validate_bg_pnf = _create_validator(pnf, "Invalid PNF")
validate_bg_vat = _create_validator(bg_vat, "Invalid VAT (Bulgaria)")
validate_br_cnpj = _create_validator(cnpj, "Invalid CNPJ")
validate_br_cpf = _create_validator(cpf, "Invalid CPF")
validate_by_unp = _create_validator(unp, "Invalid UNP")
validate_ca_bc_phn = _create_validator(bc_phn, "Invalid BC PHN")
validate_ca_bn = _create_validator(bn, "Invalid BN")
validate_ca_sin = _create_validator(sin, "Invalid SIN")
validate_ch_ssn = _create_validator(ch_ssn, "Invalid SSN (Switzerland)")
validate_ch_uid = _create_validator(ch_uid, "Invalid UID (Switzerland)")
validate_ch_vat = _create_validator(ch_vat, "Invalid VAT (Switzerland)")
validate_cl_rut = _create_validator(rut, "Invalid RUT")
validate_cn_ric = _create_validator(ric, "Invalid RIC")
validate_cn_uscc = _create_validator(uscc, "Invalid USCC")
validate_co_nit = _create_validator(co_nit, "Invalid NIT (Colombia)")
validate_cr_cpf = _create_validator(cr_cpf, "Invalid CPF (Costa Rica)")
validate_cr_cpj = _create_validator(cpj, "Invalid CPJ")
validate_cr_cr = _create_validator(cr, "Invalid CR")
validate_cu_ni = _create_validator(ni, "Invalid NI")
validate_cz_dic = _create_validator(dic, "Invalid DIČ")
validate_cz_rc = _create_validator(rc, "Invalid RČ")
validate_de_idnr = _create_validator(de_idnr, "Invalid IdNr")
validate_de_ustid = _create_validator(ustid, "Invalid Ust ID Nr.")
validate_dk_cpr = _create_validator(cpr, "Invalid CPR")
validate_dk_cvr = _create_validator(cvr, "Invalid CVR")
validate_do_cedula = _create_validator(cedula, "Invalid Cedula")
validate_do_rnc = _create_validator(rnc, "Invalid RNC")
validate_ec_ci = _create_validator(ci, "Invalid CI")
validate_ec_ruc = _create_validator(ec_ruc, "Invalid RUC (Ecuador)")
validate_ee_isikukood = _create_validator(isikukood, "Invalid Isikukood")
validate_ee_kmkr = _create_validator(kmkr, "Invalid KMKR")
validate_es_cif = _create_validator(cif, "Invalid CIF")
validate_es_dni = _create_validator(dni, "Invalid DNI")
validate_es_nie = _create_validator(nie, "Invalid NIE")
validate_es_nif = _create_validator(es_nif, "Invalid NIF (Spain)")
validate_fi_alv = _create_validator(alv, "Invalid ALV")
validate_fi_hetu = _create_validator(hetu, "Invalid HETU")
validate_fi_ytunnus = _create_validator(ytunnus, "Invalid Y-tunnus")
validate_fr_nir = _create_validator(nir, "Invalid NIR")
validate_fr_siren = _create_validator(siren, "Invalid SIREN")
validate_fr_siret = _create_validator(siret, "Invalid SIRET")
validate_fr_tva = _create_validator(fr_tva, "Invalid TVA (France)")
validate_gb_nhs = _create_validator(nhs, "Invalid NHS")
validate_gb_utr = _create_validator(utr, "Invalid UTR")
validate_gb_vat = _create_validator(gb_vat, "Invalid VAT (United Kingdom)")
validate_gr_amka = _create_validator(amka, "Invalid AMKA")
validate_gr_fpa = _create_validator(fpa, "Invalid FPA")
validate_gt_nit = _create_validator(gt_nit, "Invalid NIT (Guatemala)")
validate_hr_oib = _create_validator(oib, "Invalid OIB")
validate_id_nik = _create_validator(nik, "Invalid NIK")
validate_id_npwp = _create_validator(npwp, "Invalid NPWP")
validate_ie_pps = _create_validator(pps, "Invalid PPS")
validate_ie_vat = _create_validator(ie_vat, "Invalid VAT (Ireland)")
validate_il_company = _create_validator(il_company, "Invalid Company Number (Israel)")
validate_il_idnr = _create_validator(il_idnr, "Invalid Identity Number (Israel)")
validate_in_aadhaar = _create_validator(aadhaar, "Invalid Aadhaar")
validate_in_epic = _create_validator(epic, "Invalid EPIC")
validate_in_gstin = _create_validator(gstin, "Invalid GSTIN")
validate_in_pan = _create_validator(pan, "Invalid PAN")
validate_in_vid = _create_validator(vid, "Invalid VID")
validate_is_kennitala = _create_validator(kennitala, "Invalid Kennitala")
validate_is_vsk = _create_validator(vsk, "Invalid VSK")
validate_it_codice_fiscale = _create_validator(codicefiscale, "Invalid Codice Fiscale")
validate_it_piva = _create_validator(piva, "Invalid Partita IVA")
validate_mx_curp = _create_validator(curp, "Invalid CURP")
validate_mx_rfc = _create_validator(rfc, "Invalid RFC")
validate_my_nric = _create_validator(nric, "Invalid NRIC")
validate_nl_bsn = _create_validator(bsn, "Invalid BSN")
validate_no_fodselsnummer = _create_validator(fodselsnummer, "Invalid Fødselsnummer")
validate_no_mva = _create_validator(mva, "Invalid MVA")
validate_no_orgnr = _create_validator(orgnr, "Invalid Orgnr (Norway)")
validate_nz_ird = _create_validator(ird, "Invalid IRD")
validate_pe_cui = _create_validator(cui, "Invalid CUI (Peru)")
validate_pe_ruc = _create_validator(pe_ruc, "Invalid RUC (Peru)")
validate_pk_cnic = _create_validator(cnic, "Invalid CNIC")
validate_pl_nip = _create_validator(nip, "Invalid NIP")
validate_pl_pesel = _create_validator(pesel, "Invalid PESEL")
validate_pl_regon = _create_validator(regon, "Invalid REGON")
validate_pt_cc = _create_validator(cc, "Invalid CC")
validate_pt_nif = _create_validator(pt_nif, "Invalid NIF (Portugal)")
validate_py_ruc = _create_validator(py_ruc, "Invalid RUC (Paraguay)")
validate_ro_cf = _create_validator(cf, "Invalid CF")
validate_ro_cnp = _create_validator(cnp, "Invalid CNP")
validate_ro_cui = _create_validator(ro_cui, "Invalid CUI (Romania)")
validate_ru_inn = _create_validator(inn, "Invalid ИНН")
validate_ru_ogrn = _create_validator(ogrn, "Invalid ОГРН")
validate_se_orgnr = _create_validator(se_orgnr, "Invalid Orgnr (Sweden)")
validate_se_personnummer = _create_validator(personnummer, "Invalid Personnummer")
validate_se_vat = _create_validator(se_vat, "Invalid VAT (Sweden)")
validate_sk_dph = _create_validator(dph, "Invalid IČ DPH")
validate_sk_rc = _create_validator(sk_rc, "Invalid RČ (Slovakia)")
validate_sv_nit = _create_validator(sv_nit, "Invalid NIT (El Salvador)")
validate_th_pin = _create_validator(th_pin, "Invalid PIN (Thailand)")
validate_th_tin = _create_validator(th_tin, "Invalid TIN (Thailand)")
validate_tr_tcno = _create_validator(tckimlik, "Invalid T.C. Kimlik No.")
validate_tr_vkn = _create_validator(vkn, "Invalid VKN")
validate_ua_edrpou = _create_validator(edrpou, "Invalid ЄДРПОУ")
validate_ua_rntrc = _create_validator(rntrc, "Invalid РНОКПП")
validate_us_ein = _create_validator(ein, "Invalid EIN")
validate_us_itin = _create_validator(itin, "Invalid ITIN")
validate_us_ssn = _create_validator(ssn, "Invalid SSN")
validate_us_tin = _create_validator(us_tin, "Invalid TIN (United States)")
validate_uy_rut = _create_validator(uy_rut, "Invalid RUT (Uruguay)")
validate_ve_rif = _create_validator(rif, "Invalid RIF")
validate_vn_mst = _create_validator(mst, "Invalid MST")
validate_za_id = _create_validator(za_id, "Invalid ID (South Africa)")
validate_za_tin = _create_validator(za_tin, "Invalid TIN (South Africa)")
