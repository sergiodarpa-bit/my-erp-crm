{
    "name": "my-erp-crm: Provider (M29) - domini, DNS, posta, hosting",
    "summary": "Inventario e automazione di domini, DNS, caselle di posta e hosting "
               "per la clinica e per i clienti del servizio provider sanitario.",
    "description": """
Modulo M29 dell'ecosistema KSM.

- inventario unico di domini, record DNS, caselle e siti, per cliente;
- scadenze dei domini con avvisi a 60, 30 e 7 giorni;
- modelli DNS per la posta (MX, SPF, DKIM, DMARC, MTA-STS, TLS-RPT);
- politiche di conservazione e pulizia degli allegati, con blocco legale;
- registro di ogni operazione verso i servizi esterni;
- connettori OVH (registrar e DNS) e Cloudflare (DNS), in questa versione
  in SOLA LETTURA: le credenziali arrivano solo dalle variabili d'ambiente.
""",
    "version": "0.1",
    "category": "Services",
    "author": "my-erp-crm",
    "website": "https://github.com/sergiodarpa-bit/my-erp-crm",
    "license": "LGPL-3",
    "depends": ["base", "mail"],
    "data": [
        "security/provider_security.xml",
        "security/ir.access.csv",
        "data/provider_dns_modelli.xml",
        "data/ir_cron.xml",
        "views/provider_cliente_views.xml",
        "views/provider_dominio_views.xml",
        "views/provider_casella_views.xml",
        "views/provider_sito_views.xml",
        "views/provider_conservazione_views.xml",
        "views/provider_operazione_views.xml",
        "views/provider_menu.xml",
    ],
    "installable": True,
    "application": True,
}
