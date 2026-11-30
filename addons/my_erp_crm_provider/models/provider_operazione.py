from odoo import api, fields, models
from odoo.exceptions import UserError


class ProviderOperazione(models.Model):
    """Registro di ogni operazione verso i servizi esterni: chi, cosa, quando, esito.

    Le righe non si modificano e non si cancellano dall'interfaccia: sono la prova.
    """
    _name = "provider.operazione"
    _description = "Provider: registro delle operazioni"
    _order = "create_date desc, id desc"

    name = fields.Char("Operazione", required=True, readonly=True)
    connettore = fields.Selection(
        [("ovh", "OVH"), ("cloudflare", "Cloudflare"), ("stalwart", "Stalwart"),
         ("piler", "Piler"), ("cloud", "Cloud"), ("interno", "Interno")],
        required=True, readonly=True)
    esito = fields.Selection([("ok", "Riuscita"), ("errore", "Errore")], required=True, readonly=True)
    dettaglio = fields.Text(readonly=True)
    cliente_id = fields.Many2one("provider.cliente", readonly=True, ondelete="set null")
    dominio_id = fields.Many2one("provider.dominio", readonly=True, ondelete="set null")
    utente_id = fields.Many2one("res.users", default=lambda self: self.env.user, readonly=True)

    @api.model
    def registra(self, name, connettore, esito, dettaglio="", cliente=None, dominio=None):
        return self.sudo().create({
            "name": name, "connettore": connettore, "esito": esito, "dettaglio": dettaglio or "",
            "cliente_id": cliente.id if cliente else False,
            "dominio_id": dominio.id if dominio else False,
        })

    def write(self, vals):
        if not self.env.su:
            raise UserError(self.env._("Il registro delle operazioni non si modifica."))
        return super().write(vals)

    def unlink(self):
        raise UserError(self.env._("Il registro delle operazioni non si cancella."))
