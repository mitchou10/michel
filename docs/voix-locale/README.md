# Reconnaître ta voix sur ta machine

Avec ce guide, ta voix ne quitte pas ta machine : un programme séparé, `whisper.cpp`, la
transforme en texte sur place. **Il ne fait pas partie de Michel**, et tu n'en as pas besoin
pour [dicter](../voix/README.md) avec un service en ligne. Pour Ubuntu 26.04.

## 1. Installer le programme

```bash
sudo apt install whisper.cpp libggml0-backend-vulkan
```

Les deux viennent des dépôts d'Ubuntu. Le second fait travailler la puce graphique, même celle
intégrée au processeur : c'est environ 8 fois plus rapide avec le modèle conseillé.

## 2. Télécharger un modèle

Le modèle est le fichier qui sait reconnaître la parole. Voici celui que je conseille,
« large-v3-turbo » (574 Mo) :

```bash
mkdir -p ~/.local/share/whisper
cd ~/.local/share/whisper
wget https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-large-v3-turbo-q5_0.bin
echo "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2  ggml-large-v3-turbo-q5_0.bin" | sha256sum -c
```

La dernière ligne doit répondre `ggml-large-v3-turbo-q5_0.bin: OK` (ou `Réussi`). Sinon, supprime le fichier et
recommence.

C'est un modèle Whisper d'OpenAI, sous licence MIT, converti par l'auteur de `whisper.cpp`.
L'adresse désigne une version précise du fichier : il ne peut pas changer sans que la
vérification échoue.

## 3. Lancer le programme

```bash
whisper-server --host 127.0.0.1 --port 8910 \
  --inference-path /v1/audio/transcriptions \
  -m ~/.local/share/whisper/ggml-large-v3-turbo-q5_0.bin
```

Parmi les premières lignes, cherche `using Vulkan0 backend` : la puce graphique est utilisée. Si elle
n'y est pas, prends plutôt le modèle « small », [plus bas](#quel-modèle-choisir).

Laisse ce terminal ouvert ; Ctrl+C l'arrête. `127.0.0.1` veut dire que seule ta machine peut lui
parler, pas les autres appareils du réseau. Pour le vérifier, dans un autre terminal :

```bash
ss -ltn 'sport = :8910'
```

La réponse doit montrer `127.0.0.1:8910`, et surtout pas `0.0.0.0:8910`.

## 4. Régler Michel

Dans les réglages, sous « Reconnaissance vocale » :

1. Active « Utiliser la reconnaissance vocale ».
2. Fournisseur : « whisper.cpp ». Son adresse est `http://127.0.0.1:8910/v1`, celle de l'étape 3.
3. Laisse la clé et le modèle vides : le programme utilise le modèle lancé à l'étape 3.
4. Choisis ta langue parlée, puis clique sur « Tester ».

Ensuite, clique sur le micro de la barre et [parle](../voix/README.md#parler).

## Quel modèle choisir

| Modèle | Fichier | Attente | Mots faux en français | en anglais |
|---|---|---|---|---|
| `large-v3-turbo-q5_0`, puce graphique | 574 Mo | 4 s | 4 % | moins de 1 % |
| `large-v3-turbo-q5_0`, sans | 574 Mo | 31 s | 2 % | 1 % |
| `small-q5_1`, puce graphique | 190 Mo | 1 à 2 s | 13 % | 2 % |
| `small-q5_1`, sans | 190 Mo | 6 à 7 s | 16 % | 1 % |
| `base-q5_1`, sans | 60 Mo | 1,5 s | 28 % | 2 % |

En mémoire, compte environ 750 Mo pour « large-v3-turbo » et 460 Mo pour « small ».

Mesuré sur un ordinateur portable (Intel i5-1245U et sa puce graphique intégrée), avec le paquet d'Ubuntu et
des extraits publics de livres lus à voix haute : 3 à 10 par langue et par ligne. C'est peu : lis ces
chiffres comme un ordre de grandeur. Ces livres sont difficiles, avec
des mots anciens : une phrase courante passe en général mieux. Ton ordinateur donnera d'autres
temps.

Le temps dépend peu de la longueur : dicter 5 ou 20 secondes demande presque la même attente.

Pour un autre modèle, remplace son nom et sa somme dans les étapes 2 et 3 :

| Modèle | Somme SHA-256 |
|---|---|
| `base-q5_1` | `422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898` |
| `small-q5_1` | `ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb` |

## Le lancer avec la session

Facultatif : il garde alors sa mémoire occupée en permanence. Crée le fichier
`~/.config/systemd/user/whisper.service` :

```ini
[Unit]
Description=Reconnaissance vocale locale

[Service]
ExecStart=/usr/bin/whisper-server --host 127.0.0.1 --port 8910 --inference-path /v1/audio/transcriptions -m %h/.local/share/whisper/ggml-large-v3-turbo-q5_0.bin
Restart=on-failure

[Install]
WantedBy=default.target
```

Puis :

```bash
systemctl --user enable --now whisper.service
```

## Bon à savoir

- `whisper-server` ne demande pas de clé. Tant qu'il tourne, les programmes de ta machine et les
  pages web que tu ouvres peuvent lui envoyer du son à transcrire. Ils n'ont pas accès au tien,
  mais peuvent occuper ton processeur : arrête-le quand tu ne t'en sers pas.
- Dans un silence ou un bruit, ces modèles inventent parfois une phrase. Relis toujours.

## Tout retirer

```bash
systemctl --user disable --now whisper.service   # seulement si tu l'as créé
rm -f ~/.config/systemd/user/whisper.service
rm -r ~/.local/share/whisper
sudo apt remove whisper.cpp libggml0-backend-vulkan
sudo apt autoremove
```

Puis coupe la reconnaissance vocale dans les réglages de Michel.

## Si ça ne marche pas

| Message | À vérifier |
|---|---|
| service injoignable | le programme de l'étape 3 tourne-t-il encore ? Le port est-il le même ? |
| adresse ou modèle introuvable | `--inference-path` est-il écrit comme à l'étape 3 ? L'adresse finit-elle par `/v1` ? |
| le terminal dit que le modèle est introuvable | le chemin après `-m`, et l'étape 2 |

---

[← Dicter au lieu d'écrire](../voix/README.md) · [Sommaire](../README.md) · [Écouter les réponses →](../lecture/README.md)
