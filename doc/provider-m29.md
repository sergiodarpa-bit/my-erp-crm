# Provider M29: domini, DNS, posta e hosting

Il modulo `my_erp_crm_provider` è il punto unico da cui si gestiscono domini, record DNS,
caselle di posta e siti ospitati, per la clinica e per i clienti del servizio provider.
Documento di architettura e confronto delle opzioni (hosting, server di posta, pulizia degli
allegati): «M29 Provider sanitario: domini, posta, hosting» (documento del progetto Provider).

## Che cosa fa la versione 0.1

- **Inventario**: clienti, domini, record DNS, caselle, siti, politiche di conservazione.
- **Registro delle operazioni**: ogni chiamata a un servizio esterno lascia una riga
  (chi, cosa, quando, esito). Le righe non si modificano e non si cancellano.
- **Connettori in sola lettura**: OVH (domini e zone DNS) e Cloudflare (DNS). In questa
  versione nessun connettore scrive verso l'esterno.
- **Modello DNS per la posta**: MX, SPF, DMARC, MTA-STS, TLS-RPT, autoconfig. Applicarlo
  crea solo i record **attesi** nel gestionale; non pubblica nulla. Il nome del server di
  posta è un segnaposto (`mx.server-posta.invalid.`) finché il server non esiste.
- **Controllo di deriva**: confronta i record pubblicati con quelli attesi
  (uguale, diverso, mancante, solo pubblicato).
- **Avvisi di scadenza** a 60, 30 e 7 giorni per i domini attivi senza rinnovo automatico.
  I domini segnati «Ignorato» (scaduti o non più usati) restano fuori.

Il modulo **non** è nell'elenco `APPS` di produzione: va installato a mano quando serve.

## Variabili d'ambiente (mai nel database, mai nel repo)

| Variabile | A cosa serve |
|---|---|
| `PROVIDER_OVH_APP_KEY`, `PROVIDER_OVH_APP_SECRET`, `PROVIDER_OVH_CONSUMER_KEY` | API OVH. La chiave va creata con i soli diritti `GET /domain*` |
| `PROVIDER_OVH_ENDPOINT` | facoltativa, predefinita `https://eu.api.ovh.com/1.0` |
| `PROVIDER_CLOUDFLARE_TOKEN` | token Cloudflare con il solo permesso Zone → DNS → Read |

Senza variabili il connettore si ferma e scrive nel registro **quale** variabile manca
(mai il valore).

## Azioni pianificate

Tre azioni, tutte **spente** all'installazione: sincronizzazione domini da OVH, avvisi di
scadenza, controllo DNS. Si accendono da *Impostazioni → Tecnico → Azioni pianificate* dopo
aver messo le chiavi.

## Prossime versioni

1. Connettore Stalwart (domini di posta, caselle, quote, chiavi DKIM).
2. Scritture DNS e rinnovi verso OVH/Cloudflare, ognuna con conferma e riga di registro.
3. Pulizia degli allegati secondo le politiche di conservazione, con archivio Piler.
4. Pagina nel portale cliente e collegamento agli abbonamenti di vendita.

## Prove

```bash
./odoo-bin --addons-path=addons,odoo/addons -d prova -i my_erp_crm_provider \
  --test-tags /my_erp_crm_provider --stop-after-init
```
