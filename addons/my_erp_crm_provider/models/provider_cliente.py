from odoo import fields, models


class ProviderCliente(models.Model):
    """Cliente del servizio provider: la clinica stessa o un cliente esterno."""
    _name = "provider.cliente"
    _description = "Provider: cliente"
    _inherit = ["mail.thread"]

    name = fields.Char(related="partner_id.name", store=True, readonly=True)
    partner_id = fields.Many2one("res.partner", "Contatto", required=True, ondelete="restrict",
                                 tracking=True)
    stato = fields.Selection([("prova", "In prova"), ("attivo", "Attivo"), ("sospeso", "Sospeso"),
                              ("chiuso", "Chiuso")], default="prova", required=True, tracking=True)
    dpa_firmato = fields.Boolean("Contratto di trattamento dati (DPA) firmato", tracking=True)
    dpa_data = fields.Date("Data firma DPA")
    accesso_solo_vpn = fields.Boolean(
        "Accesso solo da KSM VPN", default=True, tracking=True,
        help="IMAP, invio autenticato, webmail e pannello raggiungibili solo dalla KSM VPN.")
    dominio_ids = fields.One2many("provider.dominio", "cliente_id", "Domini")
    conservazione_ids = fields.One2many("provider.conservazione", "cliente_id", "Conservazione")
    operazione_ids = fields.One2many("provider.operazione", "cliente_id", "Operazioni")
    dominio_count = fields.Integer(compute="_compute_conteggi")
    casella_count = fields.Integer(compute="_compute_conteggi")

    _partner_unico = models.Constraint("UNIQUE(partner_id)", "Questo contatto è già un cliente provider.")

    def _compute_conteggi(self):
        for cliente in self:
            cliente.dominio_count = len(cliente.dominio_ids)
            cliente.casella_count = len(cliente.dominio_ids.casella_ids)
