from odoo import api, fields, models

from odoo.addons.my_erp_crm_provider.connettori import (
    ConnettoreCloudflare,
    ConnettoreErrore,
    ConnettoreOvh,
)

TIPI = [("A", "A"), ("AAAA", "AAAA"), ("CNAME", "CNAME"), ("MX", "MX"), ("TXT", "TXT"),
        ("SRV", "SRV"), ("CAA", "CAA"), ("NS", "NS")]


class ProviderDnsModello(models.Model):
    """Modello di record DNS da applicare a un dominio (es. tutto il necessario per la posta)."""
    _name = "provider.dns.modello"
    _description = "Provider: modello DNS"

    name = fields.Char(required=True)
    riga_ids = fields.One2many("provider.dns.modello.riga", "modello_id", "Righe")

    def _applica(self, dominio):
        """Crea o aggiorna sul dominio i record attesi; {dominio} nel valore diventa il nome."""
        self.ensure_one()
        Record = self.env["provider.dns.record"]
        for riga in self.riga_ids:
            valore = riga.valore.replace("{dominio}", dominio.name)  # noqa: RUF027 segnaposto letterale
            esistente = Record.search([("dominio_id", "=", dominio.id), ("tipo", "=", riga.tipo),
                                       ("nome", "=", riga.nome), ("origine", "=", "modello"),
                                       ("modello_riga_id", "=", riga.id)], limit=1)
            if esistente:
                esistente.valore_atteso = valore
            else:
                Record.create({"dominio_id": dominio.id, "tipo": riga.tipo, "nome": riga.nome,
                               "valore_atteso": valore, "ttl": riga.ttl, "origine": "modello",
                               "modello_riga_id": riga.id})


class ProviderDnsModelloRiga(models.Model):
    _name = "provider.dns.modello.riga"
    _description = "Provider: riga di modello DNS"
    _order = "sequence, id"

    sequence = fields.Integer(default=10)
    modello_id = fields.Many2one("provider.dns.modello", required=True, ondelete="cascade")
    tipo = fields.Selection(TIPI, required=True)
    nome = fields.Char(required=True, default="@")
    valore = fields.Char(required=True, help="{dominio} viene sostituito con il nome del dominio.")
    ttl = fields.Integer(default=3600)
    note = fields.Char()


class ProviderDnsRecord(models.Model):
    """Record DNS: quello ATTESO (da modello o a mano) e quello PUBBLICATO (letto dal fornitore)."""
    _name = "provider.dns.record"
    _description = "Provider: record DNS"
    _order = "dominio_id, tipo, nome"

    dominio_id = fields.Many2one("provider.dominio", required=True, ondelete="cascade")
    tipo = fields.Selection(TIPI, required=True)
    nome = fields.Char(required=True, default="@")
    valore_atteso = fields.Char()
    valore_pubblicato = fields.Char(readonly=True)
    verificato = fields.Boolean("Letto dal fornitore", readonly=True)
    ttl = fields.Integer(default=3600)
    origine = fields.Selection([("modello", "Modello"), ("manuale", "Manuale"),
                                ("importato", "Importato")], default="manuale", required=True)
    modello_riga_id = fields.Many2one("provider.dns.modello.riga", ondelete="set null")
    stato = fields.Selection([("da_verificare", "Da verificare"), ("ok", "Uguale"),
                              ("diverso", "Diverso"), ("mancante", "Mancante"),
                              ("in_piu", "Solo pubblicato")],
                             compute="_compute_stato", store=True)

    @api.depends("valore_atteso", "valore_pubblicato", "verificato")
    def _compute_stato(self):
        for r in self:
            if not r.verificato:
                r.stato = "da_verificare"
            elif r.valore_atteso and not r.valore_pubblicato:
                r.stato = "mancante"
            elif not r.valore_atteso:
                r.stato = "in_piu"
            elif _normalizza(r.valore_atteso) == _normalizza(r.valore_pubblicato):
                r.stato = "ok"
            else:
                r.stato = "diverso"

    @api.model
    def _controlla_deriva(self, connettori=None):
        """Legge i record pubblicati e li confronta con quelli attesi. Sola lettura."""
        connettori = connettori or {}
        Operazione = self.env["provider.operazione"]
        domini = self.env["provider.dominio"].search([("stato", "=", "attivo"),
                                                      ("dns", "in", ("ovh", "cloudflare"))])
        for dominio in domini:
            try:
                connettore = connettori.get(dominio.dns) or (
                    ConnettoreOvh() if dominio.dns == "ovh" else ConnettoreCloudflare())
                pubblicati = connettore.elenca_record(dominio.name)
            except ConnettoreErrore as errore:
                Operazione.registra(f"Controllo DNS {dominio.name}", dominio.dns, "errore",
                                    str(errore), cliente=dominio.cliente_id, dominio=dominio)
                continue
            self._confronta(dominio, pubblicati)
            Operazione.registra(f"Controllo DNS {dominio.name}", dominio.dns, "ok",
                                f"{len(pubblicati)} record letti", cliente=dominio.cliente_id,
                                dominio=dominio)

    @api.model
    def _confronta(self, dominio, pubblicati):
        per_chiave = {}
        for p in pubblicati:
            per_chiave.setdefault((p.tipo, p.nome), []).append(p.valore)
        visti = set()
        for record in dominio.record_ids:
            chiave = (record.tipo, record.nome)
            valori = per_chiave.get(chiave, [])
            uguale = next((v for v in valori if _normalizza(v) == _normalizza(record.valore_atteso)), None)
            record.write({"valore_pubblicato": uguale if uguale is not None else (valori[0] if valori else False),
                          "verificato": True})
            visti.add(chiave)
        for (tipo, nome), valori in per_chiave.items():
            if (tipo, nome) not in visti and tipo in dict(TIPI):
                self.create({"dominio_id": dominio.id, "tipo": tipo, "nome": nome,
                             "valore_pubblicato": valori[0], "origine": "importato",
                             "verificato": True})


def _normalizza(valore):
    return " ".join((valore or "").strip().strip('"').rstrip(".").lower().split())
