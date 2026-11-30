from odoo import api, fields, models


class ProviderCasella(models.Model):
    """Casella di posta su un dominio. La creazione vera su Stalwart arriverà col connettore."""
    _name = "provider.casella"
    _description = "Provider: casella di posta"
    _order = "dominio_id, name"

    name = fields.Char("Nome casella", required=True, help="La parte prima della @.")
    dominio_id = fields.Many2one("provider.dominio", required=True, ondelete="restrict")
    cliente_id = fields.Many2one(related="dominio_id.cliente_id", store=True)
    indirizzo = fields.Char(compute="_compute_indirizzo", store=True)
    titolare_id = fields.Many2one("res.partner", "Titolare")
    tipo = fields.Selection([("persona", "Persona"), ("servizio", "Servizio / automatica"),
                             ("alias", "Alias")], default="persona", required=True)
    alias_di = fields.Char("Inoltra a")
    quota_gb = fields.Integer("Quota (GB)", default=50)
    usato_gb = fields.Float("Usato (GB)", readonly=True, digits=(16, 2))
    percentuale_usata = fields.Float(compute="_compute_percentuale", digits=(16, 1))
    ultimo_accesso = fields.Datetime(readonly=True)
    stato = fields.Selection([("da_creare", "Da creare"), ("attiva", "Attiva"),
                              ("sospesa", "Sospesa"), ("chiusa", "Chiusa")],
                             default="da_creare", required=True)

    _indirizzo_unico = models.Constraint("UNIQUE(name, dominio_id)", "Questa casella esiste già.")
    _quota_positiva = models.Constraint("CHECK(quota_gb > 0)", "La quota deve essere positiva.")

    @api.depends("name", "dominio_id.name")
    def _compute_indirizzo(self):
        for casella in self:
            casella.indirizzo = (f"{casella.name.strip().lower()}@{casella.dominio_id.name}"
                                 if casella.name and casella.dominio_id else False)

    @api.depends("usato_gb", "quota_gb")
    def _compute_percentuale(self):
        for casella in self:
            casella.percentuale_usata = 100.0 * casella.usato_gb / casella.quota_gb if casella.quota_gb else 0.0
