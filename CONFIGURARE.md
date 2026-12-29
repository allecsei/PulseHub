# Configurare

PulseHub ia singur setupurile noi din repo-urile aplicațiilor, din oră în oră. Are nevoie o singură dată de un token de citire.

1. Deschide <https://github.com/settings/personal-access-tokens/new>.
   - **Repository access**: Only select repositories: `PulseMix`, `PulseRec`, `PulseStudio`, `PulseOne`, `PulseMP-Launcher`.
   - **Permissions → Repository permissions → Contents**: Read-only. Nimic altceva.
2. În PulseHub: **Settings → Secrets and variables → Actions → New repository secret**, cu numele `APPS_TOKEN` și tokenul ca valoare.

Tokenul rămâne la GitHub și nu ajunge în niciun setup. Când expiră, faci altul și înlocuiești secretul.

## O versiune nouă

| Aplicație | În repo-ul ei, **Actions** |
|:--|:--|
| PulseMix | **Build PulseMix** → Run workflow, fără să completezi nimic |
| PulseOne | **Release** → Run workflow, scrii versiunea |
| PulseStudio | **Build** → Run workflow, bifezi „Offer this version…” |
| PulseRec | **build** → Run workflow, bifezi „Offer this version…” și scrii ce e nou |
| PulseMP Launcher | **Build** → Run workflow, bifezi „Publish this version…” |

Apoi apare aici în cel mult o oră. Ca să apară imediat: **PulseHub → Actions → Publică → Run workflow**.
