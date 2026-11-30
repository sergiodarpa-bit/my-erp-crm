"""Connettori verso i servizi esterni (registrar, DNS, posta, cloud).

Sono Python puro, senza dipendenze da Odoo, cosi' si provano da soli.
Le credenziali si leggono SOLO dalle variabili d'ambiente: mai dal database,
mai dal codice, mai in argv.
"""
from .base import (
    ConnettoreErrore,
    ConnettoreNonConfigurato,
    DominioEsterno,
    RecordDnsEsterno,
)
from .cloudflare import ConnettoreCloudflare
from .ovh import ConnettoreOvh
