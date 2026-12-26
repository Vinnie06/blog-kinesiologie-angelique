# 🌿 Blog Bien-être — Angélique Massin (Kinésiologue & Magnétiseuse)

Blog **100 % autonome, gratuit (0 €/mois) et cloud** (aucun PC à laisser allumé, totalement indépendant de JARVIS), conçu sur mesure aux couleurs de **`kinesiologue-levaudreuil-louviers.fr`** (Massin Angélique — Le Vaudreuil / Louviers / Évreux).

---

## ✨ Ce qui est inclus

- **Charte graphique identique au site Webador** : logo officiel, vert forêt `#1c604c`, menthe douce `#7bd8bc`, polices *Roboto* & *Open Sans*, navigation reliée au site principal, footer cabinet & horaires, et bouton **« Prendre RDV sur Résalib »** sur chaque article.
- **Espace rédaction visuel pour Angélique (`/admin`)** : interface en français type Word (Sveltia CMS) pour relire, modifier le texte, changer une photo, dépublier ou écrire ses propres actualités du cabinet en quelques clics.
- **Mode 1B — Brouillons automatiques + e-mail de validation** : chaque mardi et vendredi à 08h30, GitHub Actions génère un nouvel article bienveillant et conforme (cadre bien-être non médical) avec une photo apaisante, **le garde en Brouillon privé (`draft: true`)**, et envoie un e-mail à Angélique pour qu'elle le relise et publie en 1 clic.
- **Widget prêt à intégrer dans Webador** (`/widget.html`) : affiche automatiquement les 3 derniers articles publiés directement dans une page Webador (`/actualites` ou Accueil).
- **Prêt pour Facebook & Instagram plus tard** : flux RSS standard (`/rss.xml`) + export JSON (`/articles.json`) générés automatiquement à chaque publication.

---

## 🚀 Mise en ligne en 5 étapes (une seule fois, ~10 minutes)

### Étape 1 — Créer le dépôt GitHub autonome
1. Crée un nouveau dépôt GitHub **public** (nécessaire pour GitHub Pages gratuit), par exemple :
   - `blog-kinesiologie-angelique` (sur ton compte `Vinnie06`, ou sur un compte GitHub créé pour Angélique).
2. Si le nom du compte/dépôt est différent de `Vinnie06/blog-kinesiologie-angelique`, mets à jour la ligne `repo:` dans `admin/config.yml`.
3. Pousse ce dossier sur GitHub :
   ```powershell
   cd C:\Users\cuisi\blog-kinesiologie-angelique
   git init
   git branch -M main
   git add .
   git commit -m "Lancement du blog autonome Angélique Massin"
   git remote add origin https://github.com/VOTRE_COMPTE/blog-kinesiologie-angelique.git
   git push -u origin main
   ```

### Étape 2 — Activer GitHub Pages (hébergement 0 €)
1. Dans GitHub → **Settings → Pages → Build and deployment → Source** → choisis **GitHub Actions**.
2. Le workflow **« Construire et déployer le Blog »** se lance tout seul et publie le site en ~30 secondes.

### Étape 3 — Configurer les secrets automatiques (Gemini + E-mail)
Dans GitHub → **Settings → Secrets and variables → Actions → Secrets** :
- `GEMINI_API_KEY` *(obligatoire)* : clé gratuite Google AI Studio (`aistudio.google.com`) pour rédiger les brouillons + photos.
- **Pour l'alerte e-mail à Angélique** *(choisir l'un des deux, 0 €)* :
  - **Option A — Brevo (le plus simple, 300 mails/jour gratuits)** : ajoute `BREVO_API_KEY` et `BREVO_SENDER_EMAIL`.
  - **Option B — Gmail SMTP** : ajoute `SMTP_HOST` (`smtp.gmail.com`), `SMTP_PORT` (`587`), `SMTP_USER` (adresse Gmail), `SMTP_PASSWORD` (mot de passe d'application Gmail).

Dans l'onglet **Variables** (optionnel) :
- `NOTIFY_EMAIL` : `angemiel.kinesiologue@gmail.com` *(valeur par défaut déjà configurée)*.
- `BLOG_BASE_URL` : `https://blog.kinesiologue-levaudreuil-louviers.fr` *(ou l'URL `github.io` temporaire avant le sous-domaine)*.

### Étape 4 — Brancher le sous-domaine `blog.kinesiologue-levaudreuil-louviers.fr` dans Webador
1. Dans l'interface **Webador** → **Mes sites → Paramètres → Noms de domaine → Gérer DNS** :
   - Ajoute un enregistrement **`CNAME`** :
     - **Nom / Sous-domaine** : `blog`
     - **Cible / Valeur** : `VOTRE_COMPTE.github.io` *(ex. `vinnie06.github.io`)*
2. Dans GitHub → **Settings → Pages → Custom domain** : saisis `blog.kinesiologue-levaudreuil-louviers.fr`, enregistre, puis coche **Enforce HTTPS**.
3. Dans le menu Webador : ajoute un lien externe **« Blog »** pointant vers `https://blog.kinesiologue-levaudreuil-louviers.fr`.

### Étape 5 — Afficher les 3 derniers articles dans Webador (optionnel, super joli !)
Dans Webador (sur la page `/actualites` ou la page d'accueil), ajoute un bloc **« Code embarqué »** et colle simplement :
```html
<iframe
  src="https://blog.kinesiologue-levaudreuil-louviers.fr/widget.html"
  style="width:100%; min-height:470px; border:none; overflow:hidden;"
  loading="lazy"
  title="Derniers articles du blog Angélique Massin">
</iframe>
```

---

## 👩‍💻 Guide rapide pour Angélique (Modifier ou Publier un article)

1. Quand un brouillon automatique est prêt, tu reçois un **e-mail** avec un bouton direct vers **`https://blog.kinesiologue-levaudreuil-louviers.fr/admin/`**.
2. Connecte-toi (avec ton compte GitHub collaborateur ou un jeton personnel enregistré une seule fois dans le navigateur).
3. Dans la liste, clique sur le filtre **« 📝 Brouillons à valider »** (ou sur n'importe quel article déjà publié pour le modifier).
4. **Modifie librement** le titre, le texte (gras, titres, listes) ou change la photo en cliquant sur **Photo d'illustration**.
5. Quand l'article te convient, **désactive le bouton « Statut Brouillon »** tout en haut, puis clique sur **Enregistrer** : ton article apparaît en ligne en 30 secondes !
6. Pour écrire toi-même une actualité du cabinet (ex. *« Ouverture un dimanche »*, *« Nouvel atelier »*) : clique sur **« Nouvel article »**, choisis la catégorie **Actualités du cabinet**, désactive *Brouillon* et clique sur **Enregistrer**.

---

## 🛠️ Commandes locales (optionnelles pour tester sur PC)
```powershell
pip install -r requirements.txt
python scripts/build_site.py
```
Le site complet est généré dans `dist/`. Pour tester la génération d'un brouillon en local :
```powershell
$env:GEMINI_API_KEY="VOTRE_CLE"
python scripts/generate_draft.py
```
