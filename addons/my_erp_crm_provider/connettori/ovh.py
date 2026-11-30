"""Connettore OVHcloud: domini (registrar) e zone DNS, in SOLA LETTURA.

Firma delle richieste secondo la documentazione OVH:
  X-Ovh-Signature = "$1$" + sha1(AS + "+" + CK + "+" + METODO + "+" + URL + "+" + CORPO + "+" + TS)
Variabili d'ambiente: PROVIDER_OVH_APP_KEY, PROVIDER_OVH_APP_SECRET, PROVIDER_OVH_CONSUMER_KEY,
e facoltativa PROVIDER_OVH_ENDPOINT (default https://eu.api.ovh.com/1.0).
"""
import hashlib
import os
import time
from datetime import date

import requests

from .base import ConnettoreErrore, DominioEsterno, RecordDnsEsterno, leggi_ambiente

VARIABILI = ("PROVIDER_OVH_APP_KEY", "PROVIDER_OVH_APP_SECRET", "PROVIDER_OVH_CONSUMER_KEY")
ENDPOINT_PREDEFINITO = "https://eu.api.ovh.com/1.0"


def firma(app_secret, consumer_key, metodo, url, corpo, timestamp):
    grezzo = "+".join([app_secret, consumer_key, metodo.upper(), url, corpo, str(timestamp)])
    return "$1$" + hashlib.sha1(grezzo.encode("utf-8")).hexdigest()


class ConnettoreOvh:
    nome = "ovh"

    def __init__(self, ambiente=None, sessione=None, orologio=time.time):
        cred = leggi_ambiente(VARIABILI, ambiente)
        self._app_key = cred["PROVIDER_OVH_APP_KEY"]
        self._app_secret = cred["PROVIDER_OVH_APP_SECRET"]
        self._consumer_key = cred["PROVIDER_OVH_CONSUMER_KEY"]
        amb = os.environ if ambiente is None else ambiente
        self._endpoint = amb.get("PROVIDER_OVH_ENDPOINT") or ENDPOINT_PREDEFINITO
        self._sessione = sessione or requests.Session()
        self._orologio = orologio

    def _get(self, percorso):
        url = self._endpoint.rstrip("/") + percorso
        ts = int(self._orologio())
        intestazioni = {
            "X-Ovh-Application": self._app_key,
            "X-Ovh-Consumer": self._consumer_key,
            "X-Ovh-Timestamp": str(ts),
            "X-Ovh-Signature": firma(self._app_secret, self._consumer_key, "GET", url, "", ts),
            "Accept": "application/json",
        }
        risposta = self._sessione.get(url, headers=intestazioni, timeout=30)
        if risposta.status_code >= 400:
            # Si riporta solo lo stato e il percorso: mai intestazioni o firme.
            raise ConnettoreErrore(f"OVH GET {percorso}: HTTP {risposta.status_code}")
        return risposta.json()

    def elenca_domini(self):
        risultato = []
        for nome in self._get("/domain"):
            info = self._get(f"/domain/{nome}/serviceInfos")
            dettaglio = self._get(f"/domain/{nome}")
            scadenza = info.get("expiration")
            risultato.append(DominioEsterno(
                nome=nome,
                scadenza=date.fromisoformat(scadenza[:10]) if scadenza else None,
                rinnovo_automatico=bool((info.get("renew") or {}).get("automatic")),
                server_dns=[s for s in (dettaglio.get("nameServers") or []) if isinstance(s, str)],
            ))
        return risultato

    def elenca_record(self, zona):
        risultato = []
        for id_record in self._get(f"/domain/zone/{zona}/record"):
            r = self._get(f"/domain/zone/{zona}/record/{id_record}")
            nome = r.get("subDomain") or "@"
            risultato.append(RecordDnsEsterno(tipo=r.get("fieldType", ""), nome=nome,
                                              valore=r.get("target", ""), ttl=r.get("ttl"),
                                              id_esterno=str(id_record)))
        return risultato
