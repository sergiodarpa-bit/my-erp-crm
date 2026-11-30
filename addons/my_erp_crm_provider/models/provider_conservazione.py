from odoo import fields, models


class ProviderConservazione(models.Model):
    """Regole di conservazione e di pulizia degli allegati, per cliente e tipo di posta."""
    _name = "provider.conservazione"
    _description = "Provider: politica di conservazione"

    name = fields.Char(required=True)
    cliente_id = fields.Many2one("provider.cliente", required=True, ondelete="cascade")
    tipo_dato = fields.Selection(
        [("clinica", "Posta clinica"), ("amministrativa", "Posta amministrativa"),
         ("newsletter", "Newsletter e notifiche")], required=True, default="amministrativa")
    anni_conservazione = fields.Integer(
        "Anni di conservazione", required=True, default=10,
        help="Durata minima di conservazione nell'archivio. Per la posta clinica va fissata "
             "con il legale secondo il Cantone (di regola 10-20 anni).")
    giorni_prima_di_alleggerire = fields.Integer(
        "Giorni prima di togliere gli allegati dalla casella", default=365)
    soglia_allegato_mb = fields.Integer("Soglia allegato (MB)", default=10)
    giorni_prima_del_freddo = fields.Integer("Giorni prima dello storage freddo", default=180)
    blocco_legale = fields.Boolean(
        "Blocco legale", help="Sospende ogni cancellazione e spostamento per questo cliente.")
    attiva = fields.Boolean(
        default=False,
        help="La pulizia parte solo su politiche attive. Una politica clinica non si attiva "
             "senza la durata confermata dal legale.")

    _anni_positivi = models.Constraint(
        "CHECK(anni_conservazione > 0)", "Gli anni di conservazione devono essere positivi.")
