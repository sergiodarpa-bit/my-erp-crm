"""Connettore Cloudflare: zone e record DNS, in SOLA LETTURA.

Variabile d'ambiente: PROVIDER_CLOUDFLARE_TOKEN (token API con permesso Zone:DNS:Read).
"""
import requests

from .base import ConnettoreErrore, RecordDnsEsterno, leggi_ambiente

VARIABILI = ("PROVIDER_CLOUDFLARE_TOKEN",)
ENDPOINT = "https://api.cloudflare.com/client/v4"


class ConnettoreCloudflare:
    nome = "cloudflare"

    def __init__(self, ambiente=None, sessione=None):
        cred = leggi_ambiente(VARIABILI, ambiente)
        self._token = cred["PROVIDER_CLOUDFLARE_TOKEN"]
        self._sessione = sessione or requests.Session()

    def _get(self, percorso, parametri=None):
        risposta = self._sessione.get(ENDPOINT + percorso, params=parametri or {}, timeout=30,
                                      headers={"Authorization": f"Bearer {self._token}"})
        if risposta.status_code >= 400:
            raise ConnettoreErrore(f"Cloudflare GET {percorso}: HTTP {risposta.status_code}")
        corpo = risposta.json()
        if not corpo.get("success", False):
            raise ConnettoreErrore(f"Cloudflare GET {percorso}: risposta senza successo")
        return corpo

    def _id_zona(self, zona):
        risultati = self._get("/zones", {"name": zona}).get("result") or []
        if not risultati:
            raise ConnettoreErrore(f"Cloudflare: zona {zona} non trovata")
        return risultati[0]["id"]

    def elenca_record(self, zona):
        id_zona = self._id_zona(zona)
        risultato, pagina = [], 1
        while True:
            corpo = self._get(f"/zones/{id_zona}/dns_records", {"page": pagina, "per_page": 100})
            for r in corpo.get("result") or []:
                nome = r.get("name", "")
                if nome == zona:
                    nome = "@"
                elif nome.endswith("." + zona):
                    nome = nome[: -len(zona) - 1]
                risultato.append(RecordDnsEsterno(tipo=r.get("type", ""), nome=nome,
                                                  valore=r.get("content", ""), ttl=r.get("ttl"),
                                                  id_esterno=r.get("id")))
            info = corpo.get("result_info") or {}
            if pagina >= int(info.get("total_pages") or 1):
                return risultato
            pagina += 1
