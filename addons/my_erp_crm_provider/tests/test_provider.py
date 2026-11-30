from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

from odoo.addons.my_erp_crm_provider.connettori import (
    ConnettoreErrore,
    DominioEsterno,
    RecordDnsEsterno,
)


class OvhFinto:
    def __init__(self, domini=None, record=None, errore=None):
        self.domini, self.record, self.errore = domini or [], record or [], errore

    def elenca_domini(self):
        if self.errore:
            raise ConnettoreErrore(self.errore)
        return self.domini

    def elenca_record(self, zona):
        if self.errore:
            raise ConnettoreErrore(self.errore)
        return self.record


@tagged("post_install", "-at_install")
class TestProvider(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Clinica di prova"})
        cls.cliente = cls.env["provider.cliente"].create({"partner_id": cls.partner.id})

    def test_sincronizza_crea_e_aggiorna(self):
        Dominio = self.env["provider.dominio"]
        oggi = fields.Date.today()
        finto = OvhFinto([DominioEsterno("Esempio.CH", oggi + timedelta(days=90), False, ["ns1"])])
        Dominio._sincronizza_da_ovh(finto)
        dominio = Dominio.search([("name", "=", "esempio.ch")])
        self.assertEqual(len(dominio), 1)
        self.assertEqual(dominio.scadenza, oggi + timedelta(days=90))
        finto.domini[0].rinnovo_automatico = True
        Dominio._sincronizza_da_ovh(finto)
        self.assertTrue(dominio.rinnovo_automatico)
        self.assertEqual(Dominio.search_count([("name", "=", "esempio.ch")]), 1)
        ultima = self.env["provider.operazione"].search([], limit=1)
        self.assertEqual((ultima.connettore, ultima.esito), ("ovh", "ok"))

    def test_errore_del_connettore_finisce_nel_registro(self):
        self.env["provider.dominio"]._sincronizza_da_ovh(OvhFinto(errore="HTTP 403"))
        ultima = self.env["provider.operazione"].search([], limit=1)
        self.assertEqual(ultima.esito, "errore")
        self.assertIn("403", ultima.dettaglio)

    def test_registro_non_si_cancella(self):
        riga = self.env["provider.operazione"].registra("prova", "interno", "ok")
        with self.assertRaises(UserError):
            riga.unlink()
        with self.assertRaises(UserError):
            riga.with_user(self.env.ref("base.user_admin")).write({"esito": "errore"})

    def test_avviso_scadenza_solo_senza_rinnovo(self):
        oggi = fields.Date.context_today(self.env["provider.dominio"])
        Dominio = self.env["provider.dominio"]
        manuale = Dominio.create({"name": "manuale.ch", "scadenza": oggi + timedelta(days=30)})
        automatico = Dominio.create({"name": "auto.ch", "scadenza": oggi + timedelta(days=30),
                                     "rinnovo_automatico": True})
        ignorato = Dominio.create({"name": "vecchio.ch", "scadenza": oggi + timedelta(days=30),
                                   "stato": "ignorato"})
        Dominio._avvisa_scadenze()
        self.assertTrue(manuale.activity_ids)
        self.assertFalse(automatico.activity_ids)
        self.assertFalse(ignorato.activity_ids)

    def test_modello_posta_e_deriva_dns(self):
        dominio = self.env["provider.dominio"].create({"name": "esempio.ch", "cliente_id": self.cliente.id})
        dominio.azione_applica_modello_posta()
        self.assertTrue(dominio.record_ids)
        self.assertTrue(all(r.stato == "da_verificare" for r in dominio.record_ids))
        dmarc = dominio.record_ids.filtered(lambda r: r.nome == "_dmarc")
        self.assertIn("dmarc@esempio.ch", dmarc.valore_atteso)
        # Pubblicato: solo SPF uguale, DMARC diverso, un A in più; il resto manca.
        pubblicati = [RecordDnsEsterno("TXT", "@", '"v=spf1 mx -all"'),
                      RecordDnsEsterno("TXT", "_dmarc", "v=DMARC1; p=none"),
                      RecordDnsEsterno("A", "www", "192.0.2.1")]
        self.env["provider.dns.record"]._controlla_deriva({"ovh": OvhFinto(record=pubblicati)})
        stati = {(r.tipo, r.nome): r.stato for r in dominio.record_ids}
        self.assertEqual(stati["TXT", "@"], "ok")
        self.assertEqual(stati["TXT", "_dmarc"], "diverso")
        self.assertEqual(stati["MX", "@"], "mancante")
        self.assertEqual(stati["A", "www"], "in_piu")
        self.assertTrue(dominio.deriva_dns)

    def test_casella_indirizzo_e_percentuale(self):
        dominio = self.env["provider.dominio"].create({"name": "esempio.ch"})
        casella = self.env["provider.casella"].create({"name": "Medico", "dominio_id": dominio.id,
                                                       "quota_gb": 2000})
        self.assertEqual(casella.indirizzo, "medico@esempio.ch")
        casella.usato_gb = 500
        self.assertAlmostEqual(casella.percentuale_usata, 25.0)
