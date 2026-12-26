#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur automatique de brouillons SEO (Mode 1B : Brouillon privé + e-mail de validation)
pour le blog d'Angélique Massin — Kinésiologue & Magnétiseuse (Le Vaudreuil · Louviers · Évreux).

100 % autonome (Cloud GitHub Actions, aucune dépendance à JARVIS) :
  1. Choisit un sujet bien-être pertinent non encore traité (ou utilise --topic).
  2. Rédige un article doux, structuré et conforme au cadre non médical français (Gemini API).
  3. Génère une photo d'illustration apaisante (Gemini Image API) enregistrée en local.
  4. Crée content/articles/YYYY-MM-DD-<slug>.md avec `draft: true` (invisible tant qu'Angélique ne valide pas).
  5. Envoie un e-mail clair à Angélique avec le lien direct vers /admin pour relire, modifier et publier.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import smtplib
import unicodedata
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import requests
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content" / "articles"
IMAGES_DIR = ROOT / "assets" / "images" / "articles"

BLOG_BASE_URL = os.getenv("BLOG_BASE_URL", "https://blog.kinesiologue-levaudreuil-louviers.fr").rstrip("/")
NOTIFY_EMAIL = os.getenv("NOTIFY_EMAIL", "angemiel.kinesiologue@gmail.com").strip()

TOPIC_BANK = [
    ("Kinésiologie", "Comment la kinésiologie aide à apaiser le stress et la charge mentale au quotidien"),
    ("Bébés & Enfants", "Kinésiologie pour bébés : accompagner un sommeil apaisé et les émotions des tout-petits"),
    ("Magnétisme", "Magnétisme : comment se déroule une séance et quels bienfaits en attendre ?"),
    ("Gestion du stress & Émotions", "Retrouver un sommeil plus serein grâce à l'équilibre émotionnel et la kinésiologie"),
    ("Bébés & Enfants", "Aider son enfant à dépasser ses peurs scolaires et retrouver confiance grâce à la kinésiologie"),
    ("Kinésiologie", "Qu'est-ce que le test musculaire en kinésiologie ? Comprendre ce dialogue doux avec le corps"),
    ("Magnétisme animaux", "Le magnétisme pour les animaux : accompagner votre chien ou votre chat en douceur"),
    ("Gestion du stress & Émotions", "Transitions de vie, deuil ou reconversion : retrouver son équilibre intérieur"),
    ("Bébés & Enfants", "Adolescents et gestion des émotions : comment la kinésiologie soutient cette période clé"),
    ("Kinésiologie", "Combien de séances de kinésiologie prévoir et à quel rythme ?"),
    ("Gestion du stress & Émotions", "Écouter les signaux de son corps : quand le stress s'exprime par la fatigue ou les tensions"),
    ("Magnétisme", "Kinésiologie ou magnétisme : comment choisir l'accompagnement qui vous convient le mieux ?"),
    ("Bébés & Enfants", "Préparer sereinement la rentrée ou un examen grâce à la kinésiologie"),
    ("Gestion du stress & Émotions", "Hypersensibilité : transformer ses émotions intenses en force au quotidien"),
    ("Kinésiologie", "Préparer sa première séance de kinésiologie au Vaudreuil : questions fréquentes"),
    ("Magnétisme animaux", "Changement de maison, anxiété ou baisse de vitalité : soutenir son animal par le magnétisme"),
    ("Gestion du stress & Émotions", "Retrouver confiance en soi et lâcher le perfectionnisme en douceur"),
    ("Bébés & Enfants", "Accompagner l'arrivée d'un bébé dans la fratrie grâce à la kinésiologie"),
    ("Kinésiologie", "Fatigue saisonnière et baisse d'énergie : comment rééquilibrer son bien-être"),
    ("Gestion du stress & Émotions", "Trois rituels simples de respiration pour prolonger les bienfaits d'une séance à la maison"),
]


def slugify(text: str) -> str:
    norm = unicodedata.normalize("NFD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "-", norm.lower()).strip("-")
    return s[:64] or "article-kinesiologie"


def existing_titles_and_slugs() -> tuple[set[str], set[str]]:
    titles: set[str] = set()
    slugs: set[str] = set()
    if CONTENT_DIR.exists():
        for md in CONTENT_DIR.glob("*.md"):
            slugs.add(re.sub(r"^\d{4}-\d{2}-\d{2}-", "", md.stem))
            raw = md.read_text(encoding="utf-8", errors="ignore")
            if raw.startswith("---"):
                parts = raw.split("---", 2)
                if len(parts) >= 3:
                    try:
                        meta = yaml.safe_load(parts[1]) or {}
                        if meta.get("title"):
                            titles.add(slugify(meta["title"]))
                    except Exception:
                        pass
    return titles, slugs


def pick_next_topic(custom_topic: str | None, custom_category: str | None) -> tuple[str, str]:
    if custom_topic and custom_topic.strip():
        return (custom_category or "Kinésiologie").strip(), custom_topic.strip()

    seen_titles, seen_slugs = existing_titles_and_slugs()
    for cat, topic in TOPIC_BANK:
        sl = slugify(topic)
        if sl not in seen_slugs and sl not in seen_titles:
            # Vérifier aussi recouvrement de mots-clés principaux
            if not any(sl[:22] in s for s in seen_slugs):
                return cat, topic

    # Si tous les sujets de la banque ont été couverts, choisir en rotation mensuelle
    idx = datetime.now().timetuple().tm_yday % len(TOPIC_BANK)
    return TOPIC_BANK[idx]


def generate_article_with_gemini(api_key: str, category: str, topic: str) -> dict:
    prompt = f"""Tu es la plume bienveillante de Massin Angélique, kinésiologue et magnétiseuse installée au Vaudreuil (27100, près de Louviers et Évreux dans l'Eure). Ne mentionne jamais le nom "Chloro'feel" ; utilise uniquement "Massin Angélique" ou "le cabinet au Vaudreuil".

Rédige un article de blog SEO complet, chaleureux, clair et accessible sur le sujet suivant :
- Catégorie : {category}
- Sujet : {topic}

RÈGLES STRICTES (déontologie & qualité) :
1. Ton : doux, humain, pédagogue, rassurant et professionnel (vouvoiement chaleureux, style naturel et authentique).
2. Déontologie bien-être française : JAMAIS de promesse de guérison médicale, JAMAIS de diagnostic, JAMAIS d'incitation à arrêter un traitement. Parle d'accompagnement, d'apaisement, d'équilibre émotionnel, de mieux-être.
3. Ancrage local subtil : mentionne naturellement 1 ou 2 fois le cabinet au Vaudreuil (agglo Seine-Eure, Louviers, Évreux) sans sur-optimisation artificielle.
4. Structure Markdown riche : introduction empathique, 3 à 4 sous-titres `##`, des listes à puces claires, 1 citation inspirante en `>`, et une conclusion douce invitant à prendre soin de soi.
5. Longueur : 700 à 950 mots.
6. Retourne UNIQUEMENT un objet JSON valide (sans bloc ```json) avec les clés suivantes :
   - "title": titre accrocheur et doux (55 à 72 caractères max)
   - "summary": résumé engageant pour la carte et Google (140 à 165 caractères)
   - "keywords": 5 à 7 mots-clés SEO séparés par des virgules
   - "reading_time": entier (3 à 6)
   - "image_prompt": prompt en anglais décrivant une photographie apaisante, lumineuse, naturelle et douce (tons vert sauge, bois clair, lumière matinale, nature/bien-être, aucun texte, aucun visage de près)
   - "body_markdown": corps complet de l'article en Markdown (sans répéter le H1)
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "title": {"type": "STRING"},
                    "summary": {"type": "STRING"},
                    "keywords": {"type": "STRING"},
                    "reading_time": {"type": "INTEGER"},
                    "image_prompt": {"type": "STRING"},
                    "body_markdown": {"type": "STRING"},
                },
                "required": ["title", "summary", "keywords", "reading_time", "image_prompt", "body_markdown"],
            },
        },
    }
    last_err = None
    for attempt in range(1, 3):
        try:
            r = requests.post(url, json=payload, timeout=75)
            r.raise_for_status()
            data = r.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
            return json.loads(text)
        except Exception as exc:
            last_err = exc
            print(f"[DRAFT] Tentative {attempt}/2 échouée ({exc}), nouvelle tentative...")
    raise RuntimeError(f"Échec génération Gemini après 2 tentatives : {last_err}")


def generate_cover_image(api_key: str, image_prompt: str, slug: str) -> str:
    """Génère une illustration apaisante via Gemini Image API et la sauve en JPG optimisé."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = IMAGES_DIR / f"{slug}.jpg"
    full_prompt = (
        f"{image_prompt}. Soft natural daylight, serene wellness atmosphere, subtle sage green and warm cream "
        "botanical aesthetic, editorial lifestyle photography, ultra clean, no text, no letters, no watermark."
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    try:
        r = requests.post(url, json=payload, timeout=60)
        if not r.ok:
            print(f"[IMAGE] Ignorée (HTTP {r.status_code})")
            return ""
        parts = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
        for p in parts:
            inline = p.get("inlineData") or p.get("inline_data")
            if inline and inline.get("data"):
                raw = base64.b64decode(inline["data"])
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                # Recadrage propre 16:9 (1200x675) léger pour le web
                tw, th = 1200, 675
                iw, ih = im.size
                scale = max(tw / iw, th / ih)
                im = im.resize((int(iw * scale), int(ih * scale)), Image.Resampling.LANCZOS)
                left = (im.width - tw) // 2
                top = (im.height - th) // 2
                im = im.crop((left, top, left + tw, top + th))
                im.save(out_path, "JPEG", quality=86, optimize=True)
                print(f"[IMAGE OK] {out_path.name}")
                return f"/assets/images/articles/{out_path.name}"
    except Exception as exc:
        print(f"[IMAGE] Non générée ({exc})")
    return ""


def send_notification_email(title: str, category: str, summary: str, filename: str) -> None:
    """Prévient Angélique par e-mail qu'un nouveau brouillon l'attend dans /admin."""
    if not NOTIFY_EMAIL:
        return

    admin_url = f"{BLOG_BASE_URL}/admin/"
    subject = f"🌿 Nouveau brouillon d'article prêt à relire : {title}"
    html_body = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;color:#3d4341;line-height:1.6;">
      <div style="background:#1c604c;color:#ffffff;padding:22px 26px;border-radius:14px 14px 0 0;">
        <h2 style="margin:0;font-size:20px;">🌿 Nouveau brouillon prêt sur votre blog</h2>
        <p style="margin:6px 0 0;opacity:0.9;font-size:14px;">Blog Angélique Massin · Kinésiologie &amp; Magnétisme</p>
      </div>
      <div style="background:#ffffff;border:1px solid #dfeae5;border-top:none;padding:24px 26px;border-radius:0 0 14px 14px;">
        <p>Bonjour Angélique,</p>
        <p>Un nouveau brouillon d'article vient d'être préparé automatiquement pour votre blog. <strong>Il n'est pas encore visible en ligne</strong> tant que vous ne l'avez pas validé.</p>
        <div style="background:#f4faf7;border-left:4px solid #1c604c;padding:14px 16px;border-radius:8px;margin:18px 0;">
          <div style="font-size:12px;color:#1c604c;font-weight:bold;text-transform:uppercase;">{category}</div>
          <div style="font-size:17px;font-weight:bold;color:#134436;margin:4px 0 6px;">{title}</div>
          <div style="font-size:14px;color:#555e5b;">{summary}</div>
        </div>
        <p><strong>Pour le relire, le modifier ou le publier en 1 clic :</strong></p>
        <ol style="padding-left:20px;">
          <li>Ouvrez votre espace rédaction ci-dessous.</li>
          <li>Cliquez sur l'article marqué <em>📝 BROUILLON</em>.</li>
          <li>Ajustez le texte ou la photo si vous le souhaitez, puis désactivez le bouton <strong>« Statut Brouillon »</strong> et cliquez sur <strong>Enregistrer</strong>.</li>
        </ol>
        <p style="text-align:center;margin:26px 0;">
          <a href="{admin_url}" style="background:#1c604c;color:#ffffff;text-decoration:none;padding:12px 24px;border-radius:999px;font-weight:bold;display:inline-block;">
            Ouvrir mon espace rédaction (/admin) →
          </a>
        </p>
        <p style="font-size:12px;color:#88938f;">Fichier brouillon : {filename}</p>
      </div>
    </div>
    """

    # Option 1 : API Brevo (0 € jusqu'à 300 e-mails/jour)
    brevo_key = os.getenv("BREVO_API_KEY", "").strip()
    brevo_sender = os.getenv("BREVO_SENDER_EMAIL", NOTIFY_EMAIL).strip()
    if brevo_key:
        try:
            r = requests.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={"api-key": brevo_key, "Content-Type": "application/json"},
                json={
                    "sender": {"name": "Blog Angélique Massin", "email": brevo_sender},
                    "to": [{"email": NOTIFY_EMAIL, "name": "Angélique Massin"}],
                    "subject": subject,
                    "htmlContent": html_body,
                },
                timeout=20,
            )
            if r.ok:
                print(f"[EMAIL OK] Notification Brevo envoyée à {NOTIFY_EMAIL}")
                return
            print(f"[EMAIL] Brevo HTTP {r.status_code}: {r.text[:140]}")
        except Exception as exc:
            print(f"[EMAIL] Erreur Brevo : {exc}")

    # Option 2 : SMTP classique (ex. Gmail avec mot de passe d'application)
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASSWORD", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = smtp_user
            msg["To"] = NOTIFY_EMAIL
            msg.attach(MIMEText(html_body, "html", "utf-8"))
            with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as srv:
                srv.starttls()
                srv.login(smtp_user, smtp_pass)
                srv.sendmail(smtp_user, [NOTIFY_EMAIL], msg.as_string())
            print(f"[EMAIL OK] Notification SMTP envoyée à {NOTIFY_EMAIL}")
            return
        except Exception as exc:
            print(f"[EMAIL] Erreur SMTP : {exc}")

    print("[EMAIL] Aucun secret Brevo ou SMTP configuré — notification ignorée (le brouillon est bien enregistré dans /admin).")


def main() -> int:
    parser = argparse.ArgumentParser(description="Générateur de brouillon automatique — Blog Kinésiologie")
    parser.add_argument("--topic", type=str, default=None, help="Sujet personnalisé optionnel")
    parser.add_argument("--category", type=str, default=None, help="Catégorie personnalisée optionnelle")
    parser.add_argument("--publish-directly", action="store_true", help="Publier sans passer par Brouillon (déconseillé, défaut=Brouillon)")
    args = parser.parse_args()

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Variable GEMINI_API_KEY manquante (à configurer dans GitHub Secrets).")

    category, topic = pick_next_topic(args.topic, args.category)
    print(f"[DRAFT] Génération sur : [{category}] {topic}")

    art = generate_article_with_gemini(api_key, category, topic)
    title = str(art.get("title") or topic).strip()
    summary = str(art.get("summary") or "").strip()
    keywords = str(art.get("keywords") or "kinésiologie, Le Vaudreuil, Louviers, Évreux, bien-être").strip()
    reading_time = int(art.get("reading_time") or 4)
    body_md = str(art.get("body_markdown") or "").strip()
    img_prompt = str(art.get("image_prompt") or f"Serene botanical wellness scene representing {title}").strip()

    today = datetime.now().strftime("%Y-%m-%d")
    slug = slugify(title)
    image_rel = generate_cover_image(api_key, img_prompt, slug)

    CONTENT_DIR.mkdir(parents=True, exist_ok=True)
    md_filename = f"{today}-{slug}.md"
    md_path = CONTENT_DIR / md_filename

    frontmatter = {
        "draft": not args.publish_directly,
        "title": title,
        "date": today,
        "category": category,
        "summary": summary,
        "image": image_rel,
        "reading_time": reading_time,
        "author": "Angélique Massin",
        "keywords": keywords,
    }
    yaml_block = yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False).strip()
    md_path.write_text(f"---\n{yaml_block}\n---\n\n{body_md}\n", encoding="utf-8")
    print(f"[DRAFT OK] Créé : {md_path} (draft={not args.publish_directly})")

    if not args.publish_directly:
        send_notification_email(title, category, summary, md_filename)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
