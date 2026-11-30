import logging
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

from odoo.addons.my_erp_crm_provider.connettori import ConnettoreErrore, ConnettoreOvh

_logger = logging.getLogger(__name__)

SOGLIE_AVVISO = (60, 30, 7)


class ProviderDominio(models.Model):
    _name = "provider.dominio"
    _description = "Provider: dominio"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "scadenza, name"

    name = fields.Char("Dominio", required=True, tracking=True)
    cliente_id = fields.Many2one("provider.cliente", "Cliente", ondelete="restrict", tracking=True)
    registrar = fields.Selection([("ovh", "OVH"), ("altro", "Altro")], default="ovh", required=True)
    dns = fields.Selection([("ovh", "OVH"), ("cloudflare", "Cloudflare"), ("altro", "Altro")],
                           "Fornitore DNS", default="ovh", required=True, tracking=True)
    scadenza = fields.Date(tracking=True)
    rinnovo_automatico = fields.Boolean(tracking=True)
    server_dns = fields.Char("Server DNS")
    stato = fields.Selection([("attivo", "Attivo"), ("in_dismissione", "In dismissione"),
                              ("ignorato", "Ignorato")], default="attivo", required=True, tracking=True,
                             help="I domini ignorati (scaduti o non più usati) restano fuori da "
                                  "avvisi e automazioni.")
    giorni_alla_scadenza = fields.Integer(compute="_compute_giorni_alla_scadenza")
    ultima_sincronizzazione = fields.Datetime(readonly=True)
    record_ids = fields.One2many("provider.dns.record", "dominio_id", "Record DNS")
    casella_ids = fields.One2many("provider.casella", "dominio_id", "Caselle")
    sito_ids = fields.One2many("provider.sito", "dominio_id", "Siti")
    deriva_dns = fields.Boolean("Differenze DNS", compute="_compute_deriva_dns", store=True)

    _nome_unico = models.Constraint("UNIQUE(name)", "Questo dominio è già nell'inventario.")

    @api.depends("scadenza")
    def _compute_giorni_alla_scadenza(self):
        oggi = fields.Date.context_today(self)
        for dominio in self:
            dominio.giorni_alla_scadenza = (dominio.scadenza - oggi).days if dominio.scadenza else 0

    @api.depends("record_ids.stato")
    def _compute_deriva_dns(self):
        for dominio in self:
            dominio.deriva_dns = any(r.stato in ("mancante", "diverso") for r in dominio.record_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name"):
                vals["name"] = vals["name"].strip().lower().rstrip(".")
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Sincronizzazione dal registrar (sola lettura)
    # ------------------------------------------------------------------
    @api.model
    def _sincronizza_da_ovh(self, connettore=None):
        """Importa o aggiorna i domini dell'account OVH. Non scrive mai verso OVH."""
        Operazione = self.env["provider.operazione"]
        try:
            connettore = connettore or ConnettoreOvh()
            esterni = connettore.elenca_domini()
        except ConnettoreErrore as errore:
            Operazione.registra("Sincronizza domini da OVH", "ovh", "errore", str(errore))
            _logger.warning("Provider M29: sincronizzazione OVH non riuscita: %s", errore)
            return self.browse()
        ora = fields.Datetime.now()
        toccati = self.browse()
        for est in esterni:
            dominio = self.search([("name", "=", est.nome.lower())], limit=1)
            valori = {"scadenza": est.scadenza, "rinnovo_automatico": est.rinnovo_automatico,
                      "server_dns": ", ".join(est.server_dns), "registrar": "ovh",
                      "ultima_sincronizzazione": ora}
            if dominio:
                dominio.write(valori)
            else:
                dominio = self.create(dict(valori, name=est.nome))
            toccati |= dominio
        Operazione.registra("Sincronizza domini da OVH", "ovh", "ok",
                            f"{len(esterni)} domini letti")
        return toccati

    def azione_sincronizza(self):
        if not self.env.user.has_group("my_erp_crm_provider.gruppo_provider_amministratore"):
            raise UserError(self.env._("Solo un amministratore provider può sincronizzare."))
        self._sincronizza_da_ovh()

    # ------------------------------------------------------------------
    # Scadenze
    # ------------------------------------------------------------------
    @api.model
    def _avvisa_scadenze(self):
        """Crea un'attività per ogni dominio attivo senza rinnovo automatico a 60/30/7 giorni."""
        oggi = fields.Date.context_today(self)
        date_soglia = [oggi + timedelta(days=g) for g in SOGLIE_AVVISO]
        domini = self.search([("stato", "=", "attivo"), ("scadenza", "in", date_soglia)])
        for dominio in domini:
            if dominio.rinnovo_automatico:
                continue
            dominio.activity_schedule(
                "mail.mail_activity_data_todo", date_deadline=dominio.scadenza,
                summary=self.env._("Rinnovo dominio %(nome)s", nome=dominio.name),
                note=self.env._("Il dominio scade il %(data)s e non ha il rinnovo automatico.",
                                data=dominio.scadenza),
                user_id=self.env.ref("base.user_admin").id)
        return domini

    # ------------------------------------------------------------------
    # Modelli DNS
    # ------------------------------------------------------------------
    def azione_applica_modello_posta(self):
        """Crea i record ATTESI del modello posta (non pubblica nulla verso i DNS)."""
        modello = self.env.ref("my_erp_crm_provider.modello_dns_posta")
        for dominio in self:
            modello._applica(dominio)
