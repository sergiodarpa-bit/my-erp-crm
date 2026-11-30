import os
from dataclasses import dataclass, field
from datetime import date


class ConnettoreErrore(Exception):
    """Il servizio esterno ha risposto con un errore."""


class ConnettoreNonConfigurato(ConnettoreErrore):
    """Mancano le variabili d'ambiente del connettore: non si procede."""


@dataclass
class DominioEsterno:
    nome: str
    scadenza: date | None = None
    rinnovo_automatico: bool = False
    server_dns: list[str] = field(default_factory=list)


@dataclass
class RecordDnsEsterno:
    tipo: str
    nome: str
    valore: str
    ttl: int | None = None
    id_esterno: str | None = None


def leggi_ambiente(nomi, ambiente=None):
    """Legge le variabili richieste; se ne manca una, si ferma dicendo QUALE manca (mai il valore)."""
    ambiente = os.environ if ambiente is None else ambiente
    mancanti = [n for n in nomi if not ambiente.get(n)]
    if mancanti:
        raise ConnettoreNonConfigurato("Variabili d'ambiente mancanti: " + ", ".join(mancanti))
    return {n: ambiente[n] for n in nomi}
