import hashlib
from datetime import date

from odoo.tests import BaseCase, tagged

from odoo.addons.my_erp_crm_provider.connettori import (
    ConnettoreCloudflare,
    ConnettoreErrore,
    ConnettoreNonConfigurato,
    ConnettoreOvh,
)
from odoo.addons.my_erp_crm_provider.connettori.ovh import firma

AMBIENTE_OVH = {"PROVIDER_OVH_APP_KEY": "ak", "PROVIDER_OVH_APP_SECRET": "as",
                "PROVIDER_OVH_CONSUMER_KEY": "ck", "PROVIDER_OVH_ENDPOINT": "https://ovh.test/1.0"}


class Risposta:
    def __init__(self, corpo, stato=200):
        self.corpo, self.status_code = corpo, stato

    def json(self):
        return self.corpo


class SessioneFinta:
    """Risponde da una tabella percorso -> corpo e ricorda le richieste (solo GET)."""

    def __init__(self, tabella, stato=200):
        self.tabella, self.stato, self.richieste = tabella, stato, []

    def get(self, url, headers=None, params=None, timeout=None):
        self.richieste.append({"url": url, "headers": headers or {}, "params": params or {}})
        for chiave, corpo in self.tabella.items():
            if url.endswith(chiave):
                return Risposta(corpo, self.stato)
        return Risposta({}, 404)


@tagged("post_install", "-at_install")
class TestConnettori(BaseCase):

    def test_ovh_senza_variabili_non_parte(self):
        with self.assertRaises(ConnettoreNonConfigurato) as ctx:
            ConnettoreOvh(ambiente={})
        self.assertIn("PROVIDER_OVH_APP_KEY", str(ctx.exception))

    def test_ovh_firma_come_da_documentazione(self):
        atteso = "$1$" + hashlib.sha1(b"as+ck+GET+https://x/1.0/domain++1700000000").hexdigest()
        self.assertEqual(firma("as", "ck", "get", "https://x/1.0/domain", "", 1700000000), atteso)

    def test_ovh_elenca_domini(self):
        sessione = SessioneFinta({
            "/domain": ["kliniksm.com"],
            "/domain/kliniksm.com/serviceInfos": {"expiration": "2027-03-01",
                                                  "renew": {"automatic": True}},
            "/domain/kliniksm.com": {"nameServers": ["dns1.ovh.net"]},
        })
        connettore = ConnettoreOvh(ambiente=AMBIENTE_OVH, sessione=sessione, orologio=lambda: 1700000000)
        domini = connettore.elenca_domini()
        self.assertEqual(len(domini), 1)
        self.assertEqual(domini[0].nome, "kliniksm.com")
        self.assertEqual(domini[0].scadenza, date(2027, 3, 1))
        self.assertTrue(domini[0].rinnovo_automatico)
        intestazioni = sessione.richieste[0]["headers"]
        self.assertEqual(intestazioni["X-Ovh-Application"], "ak")
        self.assertTrue(intestazioni["X-Ovh-Signature"].startswith("$1$"))

    def test_ovh_errore_non_espone_segreti(self):
        sessione = SessioneFinta({"/domain": []}, stato=403)
        connettore = ConnettoreOvh(ambiente=AMBIENTE_OVH, sessione=sessione)
        with self.assertRaises(ConnettoreErrore) as ctx:
            connettore.elenca_domini()
        self.assertEqual(str(ctx.exception), "OVH GET /domain: HTTP 403")

    def test_cloudflare_record_con_paginazione(self):
        sessione = SessioneFinta({
            "/zones": {"success": True, "result": [{"id": "z1"}]},
            "/zones/z1/dns_records": {"success": True, "result_info": {"total_pages": 1},
                                      "result": [{"id": "r1", "type": "MX", "name": "esempio.ch",
                                                  "content": "mx.esempio.ch", "ttl": 300},
                                                 {"id": "r2", "type": "TXT", "name": "_dmarc.esempio.ch",
                                                  "content": "v=DMARC1; p=none", "ttl": 300}]},
        })
        connettore = ConnettoreCloudflare(ambiente={"PROVIDER_CLOUDFLARE_TOKEN": "t"}, sessione=sessione)
        record = connettore.elenca_record("esempio.ch")
        self.assertEqual([(r.tipo, r.nome) for r in record], [("MX", "@"), ("TXT", "_dmarc")])
