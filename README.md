# Il mio patrimonio

App personale per seguire gli investimenti, da usare sul telefono come un'app
(si aggiunge alla schermata Home). Non usa servizi a pagamento né crediti.

## Come funziona

- **L'app** (`index.html`) è una pagina web statica pubblicata gratis con GitHub Pages.
  Funziona anche senza connessione (`sw.js`).
- **I tuoi investimenti** (quote, capitale investito, PAC) restano salvati solo sul
  dispositivo, nel browser. Non sono in questo repository e non vengono inviati a nessuno.
  Per spostarli su un altro dispositivo: *Copia di sicurezza → Salva copia (file)*,
  poi *Carica copia* sull'altro dispositivo.
- **I prezzi** li scarica `scripts/update_prices.py`, che GitHub Actions esegue gratis due volte
  al giorno nei giorni feriali (`.github/workflows/prezzi.yml`) e salva in `prices.json`.
  Fonti pubbliche: Financial Times (fondi), Borsa Italiana (BTP ed ETF), BCE (cambi).

## Aggiungere un prodotto ai prezzi automatici

Aggiungi una riga a `isin.json`:

- fondo comune: `{"isin": "LU0000000000", "src": "ft"}` (se il fondo è in dollari aggiungi `"cur": "USD"`)
- BTP o altri titoli di Stato italiani: `"src": "btp"`
- altre obbligazioni quotate al MOT: `"src": "obbl"`
- ETF quotato a Milano: `"src": "etf"`
- azione italiana: `"src": "azione"`

Questo repository è pubblico (serve per GitHub Pages gratuito): contiene l'elenco
degli ISIN ma nessuna quantità né importo.

## Provarlo sul computer

```
python scripts/update_prices.py
python -m http.server 8000
```

poi apri http://localhost:8000
