<!doctype html>
<html lang="it">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Whatsapp-bot</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Newsreader:opsz,wght@6..72,600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="assets/app.css">
</head>
<body>
    <main>
        <header class="topbar">
            <div class="brand">
                <span class="brand-mark">W</span>
                <div class="brand-copy">
                    <h1>Whatsapp-bot</h1>
                    <p>Controllo locale per WhatsApp, MiniMax e check-in periodici.</p>
                </div>
            </div>
            <div class="top-actions">
                <span id="last-sync" class="sync-label">In attesa</span>
                <button id="refresh" type="button">Aggiorna</button>
            </div>
        </header>

        <section class="status-strip" aria-label="Stato">
            <div class="metric">
                <span>Bot</span>
                <strong id="bot-status">-</strong>
            </div>
            <div class="metric">
                <span>Modalita'</span>
                <strong id="mode-status">-</strong>
            </div>
            <div class="metric">
                <span>Check-in</span>
                <strong id="checkin-status">-</strong>
            </div>
            <div class="metric">
                <span>Intervallo</span>
                <strong id="interval-status">-</strong>
            </div>
        </section>

        <section class="layout">
            <aside class="panel controls-panel">
                <div class="panel-heading">
                    <h2>Controlli</h2>
                    <p>Le modifiche vengono salvate subito.</p>
                </div>

                <div class="control-stack">
                    <label>
                        Bot
                        <select id="bot-enabled">
                            <option value="false">Spento</option>
                            <option value="true">Acceso</option>
                        </select>
                    </label>
                    <label>
                        Modalita'
                        <select id="approval-mode">
                            <option value="dry_run">Dry run</option>
                            <option value="approve">Approva</option>
                            <option value="auto">Auto</option>
                        </select>
                    </label>
                    <label>
                        Check-in
                        <select id="checkin-enabled">
                            <option value="false">Spento</option>
                            <option value="true">Acceso</option>
                        </select>
                    </label>
                    <label>
                        Ogni minuti
                        <input id="checkin-interval" type="number" min="1" step="1">
                    </label>
                    <label>
                        Testo fisso opzionale
                        <input id="checkin-text" type="text" placeholder="vuoto = lo genera MiniMax">
                    </label>
                </div>

                <div class="guide">
                    <h2>Guida Rapida</h2>
                    <dl>
                        <dt>Bot Acceso</dt>
                        <dd>Legge i messaggi del contatto configurato.</dd>
                        <dt>Dry run</dt>
                        <dd>Crea bozze senza inviare su WhatsApp.</dd>
                        <dt>Auto</dt>
                        <dd>Genera e invia la risposta automaticamente.</dd>
                        <dt>Check-in</dt>
                        <dd>Invia un messaggio periodico generato da MiniMax.</dd>
                        <dt>Testo fisso</dt>
                        <dd>Se resta vuoto, MiniMax varia il messaggio.</dd>
                    </dl>
                </div>
            </aside>

            <section class="panel chat-panel">
                <div class="panel-heading chat-heading">
                    <div>
                        <h2>Conversazione</h2>
                        <p>Messaggi live in ordine cronologico.</p>
                    </div>
                    <span id="message-count" class="pill">0 messaggi</span>
                </div>
                <div id="messages" class="chat-log" aria-live="polite"></div>
            </section>

            <aside class="side-column">
                <article class="panel">
                    <div class="panel-heading">
                        <h2>Bozze</h2>
                        <p>Risposte proposte o inviate.</p>
                    </div>
                    <div id="drafts" class="stack-list"></div>
                </article>
                <article class="panel">
                    <div class="panel-heading">
                        <h2>Eventi</h2>
                        <p>Ultime note operative.</p>
                    </div>
                    <div id="events" class="stack-list compact"></div>
                </article>
            </aside>
        </section>
    </main>
    <script src="assets/app.js"></script>
</body>
</html>
