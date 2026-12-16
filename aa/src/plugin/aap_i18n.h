#ifndef AAP_I18N_H
#define AAP_I18N_H
/* UI localisation from the CIC's own language setting.
 *
 * Source: RHMI data model mmi.language (raDataRequestModel 231 in AAPlugin.xml), the
 * same data-update mechanism as vehicle.location; no HmiMain addresses, so it works on
 * every profile (approach from PR #38 by 0lfu). See onLanguage() in AAPlugin.cpp.
 * Numbering: only the values where the IBA ELanguage switch (0x082bc844) and the NCS
 * coding list agree are mapped: 1 de, 2/3 en, 4 es, 5 it, 6 fr, 7 nl, 17 pt; plus
 * 18 pl, the value seen in a car set to Polish (car-check: confirm with the logged
 * raw number). 8/15/16 differ between the two lists (nl/sv, fr-CA/ko, es-MX/ru) and
 * stay English until a car log shows the real meaning; the raw number is always
 * logged ("CIC language (mmi.language)").
 *
 * The English texts in the code are the keys, so internal str_eq() comparisons
 * keep working: only text sent to the HMI models is translated. This file is
 * UTF-8 without BOM (build.py checks it): ui() sends the texts as UTF-16, so
 * accents show. Polish letters (U+0100..U+017F) need that UTF-16 path: the Latin-1
 * fallback shows them as '?' (only ó survives). Table generated from a row list
 * (en, es, de, fr, it, nl, pt, pl). */

enum AapLang { AAP_EN = 0, AAP_ES, AAP_DE, AAP_FR, AAP_IT, AAP_NL, AAP_PT, AAP_PL, AAP_LANGS };

/* .bss (no static ctors on the CIC): 0 = English until read. */
static volatile int g_lang;        /* AapLang */
static int g_lang_raw;             /* last mmi.language value (0 = none yet) */

static int aap_lang_from_cic(int e) {
    switch (e) {
    case 1: return AAP_DE;
    case 4: return AAP_ES;
    case 5: return AAP_IT;
    case 6: return AAP_FR;
    case 7: return AAP_NL;
    case 17: return AAP_PT;
    case 18: return AAP_PL;  /* car-check: see the numbering note above */
    default: return AAP_EN;
    }
}

struct AapText { const char* t[AAP_LANGS]; };
static const AapText kAapTexts[] = {
 {{"Connect the phone via USB...", "Conecta el móvil por USB...", "Telefon per USB verbinden...", "Branchez le téléphone en USB...", "Collega il telefono via USB...", "Sluit de telefoon aan via USB...", "Ligue o telemóvel por USB...", "Podłącz telefon przez USB..."}},
 {{"CarPlay active - disconnect it first", "CarPlay activo - desconéctalo primero", "CarPlay aktiv - zuerst trennen", "CarPlay actif - déconnectez-le d'abord", "CarPlay attivo - scollegalo prima", "CarPlay actief - eerst verbreken", "CarPlay ativo - desligue-o primeiro", "CarPlay aktywny - najpierw go odłącz"}},
 {{"Closing previous video, wait a few seconds", "Cerrando vídeo anterior, espera unos segundos", "Vorheriges Video wird beendet, bitte warten", "Fermeture de la vidéo précédente, patientez", "Chiusura video precedente, attendi qualche secondo", "Vorige video wordt gesloten, even geduld", "A fechar o vídeo anterior, aguarde", "Zamykanie poprzedniego wideo, odczekaj chwilę"}},
 {{"libcicaa.so missing (install)", "Falta libcicaa.so (instalar)", "libcicaa.so fehlt (installieren)", "libcicaa.so manquant (installer)", "Manca libcicaa.so (installare)", "libcicaa.so ontbreekt (installeren)", "Falta libcicaa.so (instalar)", "Brak libcicaa.so (zainstaluj)"}},
 {{"Could not load libcicaa.so", "No se pudo cargar libcicaa.so", "libcicaa.so konnte nicht geladen werden", "Impossible de charger libcicaa.so", "Impossibile caricare libcicaa.so", "Kan libcicaa.so niet laden", "Não foi possível carregar libcicaa.so", "Nie można wczytać libcicaa.so"}},
 {{"libcicaa.so incompatible", "libcicaa.so incompatible", "libcicaa.so inkompatibel", "libcicaa.so incompatible", "libcicaa.so incompatibile", "libcicaa.so niet compatibel", "libcicaa.so incompatível", "libcicaa.so: niezgodna wersja"}},
 {{"Already running", "Ya en marcha", "Läuft bereits", "Déjà en cours", "Già in esecuzione", "Draait al", "Já em execução", "Już uruchomione"}},
 {{"Error starting AA", "Error arrancando AA", "Fehler beim Starten von AA", "Erreur au démarrage d'AA", "Errore avvio AA", "Fout bij starten AA", "Erro ao iniciar AA", "Błąd uruchamiania AA"}},
 {{"Error creating thread", "Error creando hilo", "Fehler beim Erstellen des Threads", "Erreur de creation du thread", "Errore creazione thread", "Fout bij maken thread", "Erro ao criar thread", "Błąd tworzenia wątku"}},
 {{"Could not load the patched DSP (reinstall)", "No se pudo cargar el DSP parcheado (reinstalar)", "Gepatchter DSP nicht ladbar (neu installieren)", "Impossible de charger le DSP modifié (réinstaller)", "Impossibile caricare il DSP modificato (reinstallare)", "Gepatchte DSP niet geladen (opnieuw installeren)", "Não foi possível carregar o DSP (reinstalar)", "Nie można wczytać DSP z łatką (przeinstaluj)"}},
 {{"Wrong HMI thread", "Hilo HMI distinto", "Falscher HMI-Thread", "Mauvais thread HMI", "Thread HMI errato", "Verkeerde HMI-thread", "Thread HMI errado", "Niewłaściwy wątek HMI"}},
 {{"Different HmiMain: not compatible", "HmiMain distinto: no compatible", "Anderes HmiMain: nicht kompatibel", "HmiMain different : incompatible", "HmiMain diverso: non compatibile", "Andere HmiMain: niet compatibel", "HmiMain diferente: incompatível", "Inny HmiMain: niezgodny"}},
 {{"CIC video services missing", "Faltan servicios de vídeo del CIC", "CIC-Videodienste fehlen", "Services vidéo du CIC absents", "Servizi video del CIC mancanti", "CIC-videodiensten ontbreken", "Faltam serviços de vídeo do CIC", "Brak usług wideo CIC"}},
 {{"Unexpected service layout", "Layout de servicios distinto", "Unerwartete Dienststruktur", "Structure des services inattendue", "Struttura servizi inattesa", "Onverwachte dienstindeling", "Estrutura de serviços inesperada", "Nieoczekiwany układ usług"}},
 {{"Could not register listener", "No se pudo registrar listener", "Listener konnte nicht registriert werden", "Impossible d'enregistrer l'écouteur", "Impossibile registrare il listener", "Kan listener niet registreren", "Não foi possível registar o listener", "Nie można zarejestrować listenera"}},
 {{"Property subscription failed", "Suscripción de propiedades falló", "Eigenschaftsabo fehlgeschlagen", "Échec de l'abonnement aux propriétés", "Sottoscrizione proprietà fallita", "Abonnement op eigenschappen mislukt", "Subscrição de propriedades falhou", "Subskrypcja właściwości nieudana"}},
 {{"Video screen busy with another source", "Pantalla de vídeo ocupada por otra fuente", "Videobild von anderer Quelle belegt", "Écran vidéo occupé par une autre source", "Schermo video occupato da un'altra sorgente", "Videoscherm bezet door andere bron", "Ecrã de vídeo ocupado por outra fonte", "Ekran wideo zajęty przez inne źródło"}},
 {{"Unexpected video table", "Tabla de vídeo distinta", "Unerwartete Videotabelle", "Table vidéo inattendue", "Tabella video inattesa", "Onverwachte videotabel", "Tabela de vídeo inesperada", "Nieoczekiwana tabela wideo"}},
 {{"Waiting for video route", "Esperando ruta de vídeo", "Warte auf Videopfad", "Attente du chemin vidéo", "In attesa del percorso video", "Wachten op videoroute", "A aguardar rota de vídeo", "Oczekiwanie na trasę wideo"}},
 {{"Video route changed by another client", "Ruta de vídeo cambiada por otro cliente", "Videopfad von anderem Client geändert", "Chemin vidéo modifié par un autre client", "Percorso video cambiato da un altro client", "Videoroute gewijzigd door andere client", "Rota de vídeo alterada por outro cliente", "Trasa wideo zmieniona przez innego klienta"}},
 {{"Video restore failed; restart the CIC", "Fallo restaurando vídeo; reinicia el CIC", "Video-Wiederherstellung fehlgeschlagen; CIC neu starten", "Échec de restauration vidéo ; redémarrez le CIC", "Ripristino video fallito; riavvia il CIC", "Video herstellen mislukt; herstart de CIC", "Falha ao restaurar vídeo; reinicie o CIC", "Błąd przywracania wideo; zrestartuj CIC"}},
 {{"Could not start cicaalive", "No se pudo arrancar cicaalive", "cicaalive konnte nicht gestartet werden", "Impossible de démarrer cicaalive", "Impossibile avviare cicaalive", "Kan cicaalive niet starten", "Não foi possível iniciar cicaalive", "Nie można uruchomić cicaalive"}},
 {{"cicaalive ended before showing video", "cicaalive terminó antes de mostrar vídeo", "cicaalive vor Videoanzeige beendet", "cicaalive s'est arrêté avant la vidéo", "cicaalive terminato prima del video", "cicaalive gestopt voor video zichtbaar was", "cicaalive terminou antes do vídeo", "cicaalive zakończył się przed wideo"}},
 {{"Action outside the HMI thread", "Acción fuera del hilo HMI", "Aktion außerhalb des HMI-Threads", "Action hors du thread HMI", "Azione fuori dal thread HMI", "Actie buiten HMI-thread", "Ação fora do thread HMI", "Akcja poza wątkiem HMI"}},
 {{"Callback outside the HMI thread", "Callback fuera del hilo HMI", "Callback außerhalb des HMI-Threads", "Callback hors du thread HMI", "Callback fuori dal thread HMI", "Callback buiten HMI-thread", "Callback fora do thread HMI", "Callback poza wątkiem HMI"}},
 {{"cicaalive missing (reinstall)", "Falta cicaalive (reinstalar)", "cicaalive fehlt (neu installieren)", "cicaalive manquant (réinstaller)", "Manca cicaalive (reinstallare)", "cicaalive ontbreekt (opnieuw installeren)", "Falta cicaalive (reinstalar)", "Brak cicaalive (przeinstaluj)"}},
 {{"Video layer busy with another client", "Capa de vídeo ocupada por otro cliente", "Videoebene von anderem Client belegt", "Couche vidéo occupée par un autre client", "Livello video occupato da un altro client", "Videolaag bezet door andere client", "Camada de vídeo ocupada por outro cliente", "Warstwa wideo zajęta przez innego klienta"}},
 {{"HMI thread not verified", "Hilo HMI no verificado", "HMI-Thread nicht verifiziert", "Thread HMI non vérifié", "Thread HMI non verificato", "HMI-thread niet geverifieerd", "Thread HMI não verificado", "Wątek HMI niezweryfikowany"}},
 {{"CIC thread not verified.", "Hilo del CIC no verificado.", "CIC-Thread nicht verifiziert.", "Thread du CIC non vérifié.", "Thread del CIC non verificato.", "CIC-thread niet geverifieerd.", "Thread do CIC não verificado.", "Wątek CIC niezweryfikowany."}},
 {{"cicaalive not installed.", "Falta cicaalive instalado.", "cicaalive ist nicht installiert.", "cicaalive n'est pas installé.", "cicaalive non installato.", "cicaalive is niet geïnstalleerd.", "cicaalive não está instalado.", "cicaalive nie jest zainstalowany."}},
 {{"CIC not responding; restart the CIC.", "El CIC no responde; reinicia el CIC.", "CIC reagiert nicht; CIC neu starten.", "Le CIC ne répond pas ; redémarrez-le.", "Il CIC non risponde; riavvia il CIC.", "De CIC reageert niet; herstart de CIC.", "O CIC não responde; reinicie o CIC.", "CIC nie odpowiada; zrestartuj CIC."}},
 {{"CIC not responding.", "El CIC no responde.", "CIC reagiert nicht.", "Le CIC ne répond pas.", "Il CIC non risponde.", "De CIC reageert niet.", "O CIC não responde.", "CIC nie odpowiada."}},
 {{"Cannot communicate with the CIC.", "No se puede comunicar con el CIC.", "Keine Kommunikation mit dem CIC.", "Communication impossible avec le CIC.", "Impossibile comunicare con il CIC.", "Kan niet communiceren met de CIC.", "Não é possível comunicar com o CIC.", "Brak komunikacji z CIC."}},
 {{"Could not complete the operation.", "No se pudo completar la operación.", "Vorgang konnte nicht abgeschlossen werden.", "L'opération n'a pas pu aboutir.", "Impossibile completare l'operazione.", "De bewerking kon niet worden voltooid.", "Não foi possível concluir a operação.", "Nie można ukończyć operacji."}},
 {{"Unknown player.", "Reproductor desconocido.", "Unbekannter Player.", "Lecteur inconnu.", "Lettore sconosciuto.", "Onbekende speler.", "Leitor desconhecido.", "Nieznany odtwarzacz."}},
 {{"A session is active or a close is pending. Press Stop.", "Hay una sesión activa o un cierre pendiente. Pulsa Detener.", "Sitzung aktiv oder wird beendet. Stopp drücken.", "Session active ou fermeture en cours. Appuyez sur Arrêter.", "Sessione attiva o in chiusura. Premi Stop.", "Sessie actief of wordt gesloten. Druk op Stop.", "Sessão ativa ou a fechar. Prima Parar.", "Sesja aktywna lub w trakcie zamykania. Naciśnij Stop."}},
 {{"Cannot prepare another session: close pending.", "No se puede preparar otra sesión: cierre pendiente.", "Keine neue Sitzung: Beenden ausstehend.", "Nouvelle session impossible : fermeture en attente.", "Impossibile preparare un'altra sessione: chiusura in corso.", "Geen nieuwe sessie mogelijk: sluiten bezig.", "Não é possível preparar outra sessão: fecho pendente.", "Nie można przygotować nowej sesji: trwa zamykanie."}},
 {{"Preparing player...", "Preparando reproductor...", "Player wird vorbereitet...", "Préparation du lecteur...", "Preparazione lettore...", "Speler voorbereiden...", "A preparar o leitor...", "Przygotowanie odtwarzacza..."}},
 {{"Stopping and releasing resources...", "Deteniendo y liberando recursos...", "Stoppe und gebe Ressourcen frei...", "Arret et libération des ressources...", "Arresto e rilascio risorse...", "Stoppen en bronnen vrijgeven...", "A parar e a libertar recursos...", "Zatrzymywanie i zwalnianie zasobów..."}},
 {{"Error; resources released.", "Error; recursos liberados.", "Fehler; Ressourcen freigegeben.", "Erreur ; ressources libérées.", "Errore; risorse rilasciate.", "Fout; bronnen vrijgegeven.", "Erro; recursos libertados.", "Błąd; zasoby zwolnione."}},
 {{"Stopped.", "Detenido.", "Gestoppt.", "Arrêté.", "Fermato.", "Gestopt.", "Parado.", "Zatrzymano."}},
 {{"Close not confirmed. Resources held; Stop retries.", "Cierre sin confirmar. Recursos retenidos; Detener lo reintenta.", "Beenden unbestätigt. Ressourcen gehalten; Stopp wiederholt.", "Fermeture non confirmée. Ressources retenues ; Arrêter réessaie.", "Chiusura non confermata. Risorse trattenute; Stop riprova.", "Sluiten niet bevestigd. Bronnen vastgehouden; Stop probeert opnieuw.", "Fecho não confirmado. Recursos retidos; Parar tenta de novo.", "Zamknięcie niepotwierdzone. Zasoby zajęte; Stop ponawia."}},
 {{"The CIC refused the close. Resources held; check the logs.", "El CIC rechazó el cierre. Recursos retenidos; revisa los logs.", "CIC hat Beenden abgelehnt. Ressourcen gehalten; Logs prüfen.", "Le CIC a refusé la fermeture. Ressources retenues ; voir les logs.", "Il CIC ha rifiutato la chiusura. Risorse trattenute; vedi i log.", "De CIC weigerde het sluiten. Bronnen vastgehouden; controleer de logs.", "O CIC recusou o fecho. Recursos retidos; ver os logs.", "CIC odrzucił zamknięcie. Zasoby zajęte; sprawdź logi."}},
 {{"Timeout waiting for CIC confirmation.", "Tiempo agotado esperando confirmación del CIC.", "Zeitüberschreitung beim Warten auf CIC.", "Délai dépassé en attendant le CIC.", "Tempo scaduto in attesa del CIC.", "Time-out bij wachten op CIC.", "Tempo esgotado a aguardar o CIC.", "Przekroczono czas oczekiwania na CIC."}},
 {{"The player ended with an error; check the logs.", "El reproductor terminó con error; revisa los logs.", "Player mit Fehler beendet; Logs prüfen.", "Le lecteur s'est arrêté sur une erreur ; voir les logs.", "Il lettore è terminato con errore; vedi i log.", "De speler stopte met een fout; zie de logs.", "O leitor terminou com erro; ver os logs.", "Odtwarzacz zakończył z błędem; sprawdź logi."}},
 {{"Timeout preparing the video; closing the session.", "Tiempo agotado preparando el vídeo; cerrando sesión.", "Zeitüberschreitung bei Videostart; Sitzung wird beendet.", "Délai dépassé pour la vidéo ; fermeture de la session.", "Tempo scaduto preparando il video; chiusura sessione.", "Time-out bij voorbereiden video; sessie wordt gesloten.", "Tempo esgotado a preparar o vídeo; a fechar sessão.", "Przekroczono czas przygotowania wideo; zamykanie sesji."}},
 {{"Player started.", "Reproductor iniciado.", "Player gestartet.", "Lecteur démarré.", "Lettore avviato.", "Speler gestart.", "Leitor iniciado.", "Odtwarzacz uruchomiony."}},
 {{"Connecting audio...", "Conectando audio...", "Audio wird verbunden...", "Connexion audio...", "Connessione audio...", "Audio verbinden...", "A ligar o audio...", "Łączenie audio..."}},
 {{"Opening video...", "Abriendo vídeo...", "Video wird geöffnet...", "Ouverture de la vidéo...", "Apertura video...", "Video openen...", "A abrir o vídeo...", "Otwieranie wideo..."}},
 {{"Connecting display...", "Conectando pantalla...", "Anzeige wird verbunden...", "Connexion de l'écran...", "Connessione schermo...", "Scherm verbinden...", "A ligar o ecrã...", "Łączenie ekranu..."}},
 {{"Starting video...", "Arrancando vídeo...", "Video wird gestartet...", "Demarrage de la vidéo...", "Avvio video...", "Video starten...", "A iniciar o vídeo...", "Uruchamianie wideo..."}},
 {{"Preparing picture...", "Preparando imagen...", "Bild wird vorbereitet...", "Préparation de l'image...", "Preparazione immagine...", "Beeld voorbereiden...", "A preparar a imagem...", "Przygotowanie obrazu..."}},
 {{"Waiting for the CIC...", "Esperando al CIC...", "Warte auf CIC...", "Attente du CIC...", "In attesa del CIC...", "Wachten op CIC...", "A aguardar o CIC...", "Oczekiwanie na CIC..."}},
 {{"Connect", "Conectar", "Verbinden", "Connecter", "Connetti", "Verbinden", "Ligar", "Połącz"}},
 {{"Disconnect", "Desconectar", "Trennen", "Déconnecter", "Disconnetti", "Verbreken", "Desligar", "Rozłącz"}},
 {{"Zoom Mode", "Modo zoom", "Zoom-Modus", "Mode zoom", "Modalità zoom", "Zoommodus", "Modo zoom", "Tryb zoom"}},
 {{"Switch Audio", "Cambiar audio", "Audio wechseln", "Changer audio", "Cambia audio", "Audio wisselen", "Mudar audio", "Przełącz audio"}},
 {{"Logging", "Registro", "Protokoll", "Journal", "Registro", "Logboek", "Registo", "Dziennik"}},
 {{"Autoconnect", "Autoconexión", "Autoverbindung", "Connexion auto", "Connessione auto", "Autoverbinden", "Ligação auto", "Autopołączenie"}},
 {{"Screen: ", "Pantalla: ", "Bild: ", "Écran : ", "Schermo: ", "Scherm: ", "Ecrã: ", "Ekran: "}},
 {{"Normal", "Normal", "Normal", "Normal", "Normale", "Normaal", "Normal", "Normalny"}},
 {{"Centred", "Centrada", "Zentriert", "Centré", "Centrato", "Gecentreerd", "Centrado", "Wyśrodkowany"}},
 {{"Left", "Izquierda", "Links", "Gauche", "Sinistra", "Links", "Esquerda", "Lewy"}},
 {{"Right", "Derecha", "Rechts", "Droite", "Destra", "Rechts", "Direita", "Prawy"}},
 {{"Full screen", "Pantalla completa", "Vollbild", "Plein écran", "Schermo intero", "Volledig scherm", "Ecrã inteiro", "Pełny ekran"}},
 {{"Stretched", "Estirada", "Gestreckt", "Étiré", "Allungato", "Uitgerekt", "Esticado", "Rozciągnięty"}},
 {{" | AA Audio", " | Audio AA", " | AA-Audio", " | Audio AA", " | Audio AA", " | AA-audio", " | Audio AA", " | Audio AA"}},
 {{" | BT Audio", " | Audio BT", " | BT-Audio", " | Audio BT", " | Audio BT", " | BT-audio", " | Audio BT", " | Audio BT"}},
 {{" | Auto", " | Auto", " | Auto", " | Auto", " | Auto", " | Auto", " | Auto", " | Auto"}},
 {{" | Logs ON", " | Logs ON", " | Logs AN", " | Logs ON", " | Log ON", " | Logs AAN", " | Logs ON", " | Logi WŁ."}},
 {{"not started", "sin iniciar", "nicht gestartet", "non démarré", "non avviato", "niet gestart", "não iniciado", "nie uruchomiono"}},
 {{"starting...", "arrancando...", "startet...", "démarrage...", "avvio...", "starten...", "a iniciar...", "uruchamianie..."}},
 {{"error creating thread", "error creando hilo", "Fehler beim Erstellen des Threads", "erreur de creation du thread", "errore creazione thread", "fout bij maken thread", "erro ao criar thread", "błąd tworzenia wątku"}},
 {{"AA certificate missing", "Falta certificado AA", "AA-Zertifikat fehlt", "Certificat AA manquant", "Certificato AA mancante", "AA-certificaat ontbreekt", "Falta certificado AA", "Brak certyfikatu AA"}},
 {{"hu.crt/hu.key missing (put AAHU.CRT/AAHU.KEY on the USB stick and reinstall)", "falta hu.crt/hu.key (pon AAHU.CRT/AAHU.KEY en el USB y reinstala)", "hu.crt/hu.key fehlt (AAHU.CRT/AAHU.KEY auf USB legen, neu installieren)", "hu.crt/hu.key manquant (AAHU.CRT/AAHU.KEY sur la cle USB, réinstaller)", "manca hu.crt/hu.key (AAHU.CRT/AAHU.KEY sulla chiavetta, reinstallare)", "hu.crt/hu.key ontbreekt (AAHU.CRT/AAHU.KEY op USB, opnieuw installeren)", "falta hu.crt/hu.key (AAHU.CRT/AAHU.KEY na pen, reinstalar)", "brak hu.crt/hu.key (wgraj AAHU.CRT/AAHU.KEY na pendrive i przeinstaluj)"}},
 {{"Waiting for phone on USB...", "Esperando móvil por USB...", "Warte auf Telefon an USB...", "Attente du téléphone en USB...", "In attesa del telefono via USB...", "Wachten op telefoon via USB...", "A aguardar telemóvel por USB...", "Oczekiwanie na telefon przez USB..."}},
 {{"No phone", "Sin móvil", "Kein Telefon", "Pas de téléphone", "Nessun telefono", "Geen telefoon", "Sem telemóvel", "Brak telefonu"}},
 {{"no Android Auto phone detected", "no se detectó móvil Android Auto", "kein Android-Auto-Telefon erkannt", "aucun téléphone Android Auto détecté", "nessun telefono Android Auto rilevato", "geen Android Auto-telefoon gevonden", "nenhum telemóvel Android Auto detetado", "nie wykryto telefonu z Android Auto"}},
 {{"Session ended", "Sesión terminada", "Sitzung beendet", "Session terminée", "Sessione terminata", "Sessie beëindigd", "Sessão terminada", "Sesja zakończona"}},
 {{"Session ended with error", "Sesión terminada con error", "Sitzung mit Fehler beendet", "Session terminée avec erreur", "Sessione terminata con errore", "Sessie beëindigd met fout", "Sessão terminada com erro", "Sesja zakończona z błędem"}},
 {{"AA: session active", "AA: sesión activa", "AA: Sitzung aktiv", "AA : session active", "AA: sessione attiva", "AA: sessie actief", "AA: sessão ativa", "AA: sesja aktywna"}},
 {{"AA: AOA accessory detected", "AA: accesorio AOA detectado", "AA: AOA-Zubehoer erkannt", "AA : accessoire AOA détecté", "AA: accessorio AOA rilevato", "AA: AOA-accessoire gevonden", "AA: acessório AOA detetado", "AA: wykryto akcesorium AOA"}},
 {{"AA: phone detected, switching to AOA", "AA: móvil detectado, cambiando a AOA", "AA: Telefon erkannt, wechsle zu AOA", "AA : téléphone détecté, passage en AOA", "AA: telefono rilevato, passaggio ad AOA", "AA: telefoon gevonden, overschakelen naar AOA", "AA: telemóvel detetado, a mudar para AOA", "AA: wykryto telefon, przełączanie na AOA"}},
};

static int aap_streq(const char* a, const char* b) {
    while (*a && *a == *b) { ++a; ++b; }
    return *a == *b;
}

/* English key -> current language. Unknown text is returned unchanged. */
static const char* tr(const char* en) {
    int l = g_lang;
    if (!en || l <= AAP_EN || l >= AAP_LANGS) return en;
    for (unsigned i = 0; i < sizeof kAapTexts / sizeof kAapTexts[0]; ++i)
        if (aap_streq(kAapTexts[i].t[AAP_EN], en)) return kAapTexts[i].t[l];
    return en;
}

/* "stage N/7: ..." (libcicaa result) -> localised prefix + same tail. */
static const char* const kAapStage[AAP_LANGS] = {"stage ", "etapa ", "Stufe ", "étape ", "fase ", "fase ", "etapa ", "etap "};
static const char* tr_stage(const char* s, char* buf, unsigned cap) {
    const char* k = "stage ";
    unsigned i = 0;
    while (k[i] && s[i] == k[i]) ++i;
    if (k[i]) return tr(s);
    int l = g_lang;
    if (l < 0 || l >= AAP_LANGS) l = AAP_EN;
    unsigned n = 0;
    for (const char* p = kAapStage[l]; *p && n + 1 < cap; ++p) buf[n++] = *p;
    for (const char* p = s + i; *p && n + 1 < cap; ++p) buf[n++] = *p;
    buf[n] = 0;
    return buf;
}
#endif
