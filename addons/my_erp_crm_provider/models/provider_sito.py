from odoo import fields, models


class ProviderSito(models.Model):
    """Sito ospitato per un dominio."""
    _name = "provider.sito"
    _description = "Provider: sito ospitato"

    name = fields.Char("Nome host", required=True, help="Es. www, oppure @ per il dominio nudo.",
                       default="www")
    dominio_id = fields.Many2one("provider.dominio", required=True, ondelete="restrict")
    cliente_id = fields.Many2one(related="dominio_id.cliente_id", store=True)
    piattaforma = fields.Selection([("statico", "Statico"), ("wordpress", "WordPress"),
                                    ("contenitore", "Contenitore")], default="contenitore",
                                   required=True)
    fornitore_cloud = fields.Selection([("infomaniak", "Infomaniak"), ("aws", "AWS Zurigo"),
                                        ("exoscale", "Exoscale"), ("altro", "Altro")],
                                       default="infomaniak", required=True)
    certificato_scadenza = fields.Date("Scadenza certificato HTTPS", readonly=True)
    backup_giornaliero = fields.Boolean(default=True)
    stato = fields.Selection([("da_creare", "Da creare"), ("attivo", "Attivo"),
                              ("sospeso", "Sospeso")], default="da_creare", required=True)
