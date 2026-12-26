# Choisir un fournisseur

Un fournisseur est le service qui fait tourner le modèle : un programme sur ta machine, ou un
site en ligne. Dans les [réglages](../ia/README.md), tu choisis son nom et Michel remplit
l'adresse. L'IA, la [dictée](../voix/README.md) et la
[lecture à voix haute](../lecture/README.md) se choisissent séparément : par exemple un modèle de ta
machine pour dicter, et un autre en ligne pour discuter.

![Le fournisseur choisi, avec son adresse, son prix et s'il a été essayé](../images/33-fournisseur.png)

Michel ne contient aucun modèle et n'en télécharge aucun.

## Sur ta machine

Rien ne part sur internet, et aucune clé n'est demandée. C'est à toi d'installer le programme et un
modèle, puis de le lancer.

| Fournisseur | Questions | Dictée | Lecture | Adresse | Essayé avec Michel |
|---|---|---|---|---|---|
| [Ollama](https://docs.ollama.com/api/openai-compatibility) | oui | non | non | `http://127.0.0.1:11434/v1` | pas encore |
| [LM Studio](https://lmstudio.ai/docs/developer/openai-compat) | oui | non | non | `http://127.0.0.1:1234/v1` | pas encore |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | oui | non | non | `http://127.0.0.1:8080/v1` | oui |
| [vLLM](https://docs.vllm.ai/) | oui | non | non | `http://127.0.0.1:8000/v1` | pas encore |
| [whisper.cpp](../voix-locale/README.md) | non | oui | non | `http://127.0.0.1:8910/v1` | oui |
| [Speaches](https://speaches-ai.github.io/speaches) | non | oui | oui | `http://127.0.0.1:8000/v1` | pas encore |
| [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI) | non | non | oui | `http://127.0.0.1:8880/v1` | pas encore |

Si le programme écoute sur un autre port, prends « Autre adresse » et corrige-la.

## En ligne

Il faut un compte et une clé, que tu crées sur le site du fournisseur. Ce que tu envoies lui
parvient, [secrets reconnus masqués](../ia/README.md#ce-qui-part-vers-le-service).

| Fournisseur | Questions | Dictée | Lecture | Prix | Essayé avec Michel |
|---|---|---|---|---|---|
| [OpenAI](https://platform.openai.com/docs) | oui | oui | non | payant | pas encore |
| [Anthropic](https://platform.claude.com/docs) | oui | non | non | payant | pas encore |
| [Mistral](https://docs.mistral.ai/) | oui | oui | oui | payant | pas encore |
| [Google Gemini](https://ai.google.dev/gemini-api/docs/openai) | oui | non | non | payant, ou gratuit avec des limites | pas encore |
| [Groq](https://console.groq.com/docs/openai) | oui | oui | non | payant, ou gratuit avec des limites | pas encore |
| [OpenRouter](https://openrouter.ai/docs) | oui | oui | non | payant, ou gratuit avec des limites | seulement la liste des modèles |
| [ElevenLabs](https://elevenlabs.io/docs/api-reference) | non | oui | oui | payant, ou gratuit avec des limites | pas encore |

« Pas encore » veut dire que l'adresse et le format viennent de la documentation du fournisseur : ça
devrait marcher, mais personne ne l'a vérifié avec une vraie clé.

Gratuit ne veut pas dire privé. Google, par exemple, [indique](https://ai.google.dev/gemini-api/docs/pricing)
que ce qui est envoyé avec l'offre gratuite peut servir à améliorer ses produits. Lis les
conditions avant de choisir.

Anthropic a son propre format, que Michel traduit. Certains de ses modèles peuvent refuser une
demande qu'ils jugent risquée, ce qui arrive aussi en sécurité informatique : Michel l'affiche, et
n'essaie pas un autre modèle à ta place.

ElevenLabs a aussi le sien, pour la dictée comme pour la lecture. Sa vitesse va de 0,7 à 1,2 : au-delà,
Michel s'arrête à cette limite.

OpenAI n'est pas proposé pour la lecture, car ses modèles qui lisent un texte
[s'arrêtent le 6 janvier 2027](https://developers.openai.com/api/docs/deprecations).

## Une clé ne part que vers son fournisseur

- Chaque clé est rangée dans le trousseau avec le serveur pour lequel tu l'as donnée. Si tu changes
  de fournisseur, l'ancienne ne part pas vers le nouveau.
- Si tu reviens en arrière, Michel retrouve la clé. « Supprimer » n'efface que celle du
  fournisseur affiché.
- Une clé tapée mais pas encore enregistrée est effacée si tu changes de fournisseur.
- Le nom du modèle est vidé aussi, car il n'existe pas ailleurs.
- Pour la dictée et la lecture, Michel redemande ton accord avant d'envoyer ta voix ou un texte à une
  nouvelle adresse.
- Michel ne change jamais de fournisseur tout seul, même après une erreur.

---

[← Réglages et IA](../ia/README.md) · [Sommaire](../README.md) · [Suivre ta consommation →](../consommation/README.md)
