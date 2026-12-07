#!/usr/bin/env python3
"""Assemble the gated delivery hub for one brand pack into 09-hub/_deploy/.

Copy this folder to <root>/09-hub/, write hub.config.json beside this file (start from
hub.config.example.json), then:

    python build.py --dry-run         # what would be published, section by section; needs no codes
    python build.py                   # build _deploy/ (HUB_VIEW_CODE must be set)
    python build.py --no-zip          # skip the zips while you iterate on the page
    python build.py --new-salt        # new salt: signs out everyone who used the old codes

Everything that goes live is named here (an allow-list). Two levels:

  view      /, /profile/<lang>/, /website/, /docs/open-items.html, /media/...
            Reduced copies made for the screen: web video, page pictures of the PDFs, previews of the
            images. No file links, no PDFs, no zips.
  download  /downloads/ and everything under /downloads/files/: the real files.

The codes come from the environment (or a gitignored 09-hub/.env), never from a file in the pack:
HUB_VIEW_CODE (required, at least 8 characters) and HUB_DOWNLOAD_CODE (optional; without it the
downloads stay locked). Codes are case-insensitive. They are hashed here with PBKDF2-SHA256 and a salt
kept in 09-hub/.gate-salt; only the hashes reach the edge function. The codes are never printed.

Output:
  _deploy/netlify.toml                    the site config (deploy from _deploy/ only)
  _deploy/netlify/edge-functions/gate.js  the gate
  _deploy/netlify/gate-config.js          hashes and salt, not served
  _deploy/public/                         the published files
  _deploy/hub-manifest.json               every published file, its level and size, not served

Python 3.10+. Optional: Pillow (webp previews; without it images are copied as they are) and PyMuPDF
(profile pages as pictures; without it the profile reader is left out and the PDFs stay downloads).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import secrets
import shutil
import sys
import zipfile
from datetime import date
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # optional
    Image = None
try:
    import fitz  # PyMuPDF, optional
except ImportError:
    fitz = None

HERE = Path(__file__).resolve().parent
ASSETS = "/_gate/assets"
FILES = "downloads/files"
LOCKED_EXT = {".pdf", ".zip", ".mov", ".srt", ".blend", ".psd", ".ai", ".eps"}
GATE_PUBLIC_EXT = {".html", ".css", ".js", ".webp", ".png", ".jpg", ".svg", ".ico", ".woff2", ".woff", ".ttf", ".otf", ".txt"}
SITE_SKIP = {"_work", "tools", "src", "README.md", "downloads", "node_modules", ".git", ".env", "__pycache__", ".netlify"}
RTL_LANGS = {"ar", "he", "fa", "ur", "ps", "sd", "ug", "yi", "dv"}
MIN_CODE = 8
DEFAULT_ITERATIONS = 20_000   # Netlify edge functions get 50 ms of CPU per request
HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")
FONT_LIST = re.compile(r"^[\w\s,\"'-]+$")

ICON_DL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></svg>'
ICON_OPEN = '<svg class="flip" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17L17 7M9 7h8v8"/></svg>'
ICON_LOCK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
ICON_CHECK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
ICON_SUN = '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
ICON_MOON = '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'

# ───────────────────────── interface text (en, fr, ar built in; others via config "strings") ─────────────────────────
# Arabic lines put the number after a label ("العدد: 3") to avoid number-noun agreement.
S = {
    "page_title": {"en": "{client} · brand pack", "fr": "{client} · pack de marque", "ar": "{client} · حزمة الهوية"},
    "gate_title": {"en": "Delivery portal · {client}", "fr": "Portail de livraison · {client}", "ar": "بوابة التسليم · {client}"},
    "dl_gate_title": {"en": "File downloads · {client}", "fr": "Téléchargements · {client}", "ar": "تنزيل الملفات · {client}"},
    "nav_bumper": {"en": "Bumper", "fr": "Logo animé", "ar": "الشعار المتحرك"},
    "nav_film": {"en": "Film", "fr": "Film", "ar": "الفيلم"},
    "nav_profile": {"en": "Profile", "fr": "Plaquette", "ar": "الملف التعريفي"},
    "nav_website": {"en": "Website", "fr": "Site web", "ar": "الموقع"},
    "nav_brand": {"en": "Brand kit", "fr": "Kit de marque", "ar": "عُدّة الهوية"},
    "nav_imagery": {"en": "Imagery", "fr": "Images", "ar": "الصور"},
    "nav_confirm": {"en": "To confirm", "fr": "À confirmer", "ar": "للتأكيد"},
    "nav_files": {"en": "Files", "fr": "Fichiers", "ar": "الملفات"},
    "eyebrow": {"en": "Preview portal", "fr": "Portail de prévisualisation", "ar": "بوابة المعاينة"},
    "hero_title": {"en": "{client}: from one logo to a complete identity.", "fr": "{client} : d’un logo à une identité complète.",
                   "ar": "{client}: من شعار واحد إلى هوية كاملة."},
    "hero_lede": {"en": "Everything made in this round on one page: watch it, read it, browse the website. Each language has its own files. This is a preview; the files are handed over once the engagement is confirmed.",
                  "fr": "Tout ce qui a été produit dans cette étape, sur une seule page : à regarder, à lire, et le site à parcourir. Chaque langue a ses propres fichiers. Ceci est une prévisualisation ; les fichiers sont remis une fois la mission confirmée.",
                  "ar": "كل ما أُنجز في هذه المرحلة في صفحة واحدة: شاهدوه، اقرؤوه، وتصفّحوا الموقع. لكل لغة ملفاتها المستقلة. هذه نسخة للمعاينة، وتُسلَّم الملفات عند اعتماد التعاقد."},
    "fact_deliverables": {"en": "{n} deliverables", "fr": "{n} livrables", "ar": "المخرجات: {n}"},
    "fact_languages": {"en": "{n} languages, kept separate", "fr": "{n} langues, chacune à part", "ar": "اللغات: {n}، كلٌّ منها مستقلة"},
    "fact_profile_pages": {"en": "{n} pages in the profile", "fr": "{n} pages de plaquette", "ar": "صفحات الملف التعريفي: {n}"},
    "fact_site_pages": {"en": "{n} pages on the website", "fr": "{n} pages sur le site", "ar": "صفحات الموقع: {n}"},
    "fact_preview": {"en": "Preview only", "fr": "Prévisualisation seulement", "ar": "للمعاينة فقط"},
    "fact_dummy": {"en": "Placeholder company data", "fr": "Données d’entreprise provisoires", "ar": "بيانات الشركة مؤقتة"},
    "bumper_title": {"en": "The 3D logo bumper", "fr": "Le logo animé en 3D", "ar": "الشعار المتحرك ثلاثي الأبعاد"},
    "bumper_lede": {"en": "The logo built and rendered in Blender, animated, with an original sound sting.",
                    "fr": "Le logo construit et rendu dans Blender, animé, avec une signature sonore originale.",
                    "ar": "الشعار مبنيّ ومُصيَّر في Blender ومتحرك، مع مقطع صوتي أصلي."},
    "in_handover": {"en": "In the hand-over", "fr": "Dans la remise", "ar": "ضمن التسليم"},
    "with_sound": {"en": "With sound", "fr": "Avec le son", "ar": "مع الصوت"},
    "silent": {"en": "Silent", "fr": "Sans le son", "ar": "بلا صوت"},
    "web_loop": {"en": "Website loop", "fr": "Boucle pour le site", "ar": "حلقة للموقع"},
    "alpha": {"en": "Transparent, for editors", "fr": "Fond transparent, pour le montage", "ar": "خلفية شفافة للمونتاج"},
    "endcard": {"en": "End card", "fr": "Image de fin", "ar": "اللقطة الأخيرة"},
    "film_title": {"en": "The brand film", "fr": "Le film de marque", "ar": "الفيلم التعريفي"},
    "film_lede": {"en": "One version per language, each with its own voice-over and titles, each ending on the 3D logo.",
                  "fr": "Une version par langue, chacune avec sa voix off et ses titres, chacune finissant sur le logo 3D.",
                  "ar": "نسخة لكل لغة، بتعليقها الصوتي وعناوينها، وتنتهي كلٌّ منها بالشعار ثلاثي الأبعاد."},
    "version": {"en": "{lang} version", "fr": "Version {lang}", "ar": "النسخة {lang}"},
    "web_copy": {"en": "Web copy", "fr": "Version web", "ar": "نسخة الويب"},
    "master": {"en": "Master", "fr": "Master", "ar": "النسخة الأصلية"},
    "high_bitrate": {"en": "MP4 · high bitrate", "fr": "MP4 · haut débit", "ar": "MP4 · جودة عالية"},
    "captions": {"en": "Captions", "fr": "Sous-titres", "ar": "الترجمة النصية"},
    "profile_title": {"en": "The company profile", "fr": "La plaquette", "ar": "الملف التعريفي"},
    "profile_lede": {"en": "One file per language, each designed for its own script direction, on a layout system the next company can reuse.",
                     "fr": "Un fichier par langue, chacun composé pour son sens d’écriture, sur un système de mise en page réutilisable.",
                     "ar": "ملف لكل لغة، مصمَّم لاتجاه كتابتها، ضمن نظام تصميم يصلح لشركات أخرى."},
    "profile_sub": {"en": "{n} pages · A4 landscape", "fr": "{n} pages · A4 paysage", "ar": "عدد الصفحات: {n} · A4 أفقي"},
    "read_pages": {"en": "Read the pages", "fr": "Lire les pages", "ar": "اقرؤوا الصفحات"},
    "screen_version": {"en": "Screen version", "fr": "Version écran", "ar": "نسخة الشاشة"},
    "print_version": {"en": "Print version", "fr": "Version impression", "ar": "نسخة الطباعة"},
    "with_bleed": {"en": "PDF · with 3 mm bleed", "fr": "PDF · fond perdu 3 mm", "ar": "PDF · مع هامش قطع 3 مم"},
    "site_title": {"en": "The website", "fr": "Le site web", "ar": "الموقع الإلكتروني"},
    "site_lede": {"en": "{n} pages across all languages. It opens here behind the same gate and is not public.",
                  "fr": "{n} pages, toutes langues confondues. Il s’ouvre ici derrière le même accès et n’est pas public.",
                  "ar": "عدد الصفحات بكل اللغات: {n}. يفتح هنا خلف البوابة نفسها، ولم يُنشر للعموم."},
    "open_site": {"en": "Open the website", "fr": "Ouvrir le site", "ar": "افتحوا الموقع"},
    "new_tab": {"en": "Opens in a new tab.", "fr": "S’ouvre dans un nouvel onglet.", "ar": "يفتح في نافذة جديدة."},
    "form_note": {"en": "The contact form sends nothing until a form service is connected.",
                  "fr": "Le formulaire de contact n’envoie rien tant qu’aucun service n’est branché.",
                  "ar": "نموذج التواصل لا يرسل شيئًا قبل ربطه بخدمة استقبال."},
    "brand_title": {"en": "The brand kit", "fr": "Le kit de marque", "ar": "عُدّة الهوية"},
    "brand_lede": {"en": "The logo as vectors and high-resolution images, the colours, the fonts and the favicons, with a usage guide.",
                   "fr": "Le logo en vectoriel et en haute définition, les couleurs, les polices et les favicons, avec un guide d’usage.",
                   "ar": "الشعار بصيغة متجهة وبدقة عالية، الألوان، الخطوط، وأيقونات الموقع، مع دليل استخدام."},
    "whole_kit": {"en": "The whole kit", "fr": "Le kit complet", "ar": "العُدّة كاملة"},
    "kit_note": {"en": "ZIP · SVG, PNG, fonts, tokens", "fr": "ZIP · SVG, PNG, polices, tokens", "ar": "ZIP · SVG وPNG وخطوط وألوان"},
    "logo_vectors": {"en": "Logo vectors", "fr": "Logo vectoriel", "ar": "الشعار بصيغة متجهة"},
    "logo_raster": {"en": "Logo, high resolution", "fr": "Logo, haute définition", "ar": "الشعار بدقة عالية"},
    "usage_guide": {"en": "Usage guide", "fr": "Guide d’usage", "ar": "دليل الاستخدام"},
    "imagery_title": {"en": "3D elements and imagery", "fr": "Éléments 3D et images", "ar": "العناصر ثلاثية الأبعاد والصور"},
    "imagery_lede": {"en": "Blender renders and a library of AI-generated images in one style. Select a picture to enlarge it.",
                     "fr": "Des rendus Blender et une bibliothèque d’images générées par IA dans un même style. Cliquez sur une image pour l’agrandir.",
                     "ar": "عناصر مُصيَّرة في Blender ومكتبة صور مولَّدة بالذكاء الاصطناعي بأسلوب واحد. اضغطوا على أي صورة لتكبيرها."},
    "from_blender": {"en": "From Blender", "fr": "Depuis Blender", "ar": "من Blender"},
    "generated": {"en": "Generated images", "fr": "Images générées", "ar": "صور مولَّدة"},
    "count": {"en": "{n} items", "fr": "{n} éléments", "ar": "العدد: {n}"},
    "confirm_title": {"en": "What we need from you", "fr": "Ce dont nous avons besoin", "ar": "ما نحتاجه منكم"},
    "confirm_lede": {"en": "Some of what is printed comes from public sources or is our drafting, and needs your approval before anything goes out.",
                     "fr": "Une partie du contenu vient de sources publiques ou de notre rédaction, et doit être validée avant toute diffusion.",
                     "ar": "بعض ما كُتب مأخوذ من مصادر عامة أو من صياغتنا، ويحتاج موافقتكم قبل النشر."},
    "confirm_lede_dummy": {"en": "Every company fact in this preview is placeholder data waiting for your real figures. The list below says what to send.",
                           "fr": "Toutes les données de l’entreprise dans cette prévisualisation sont provisoires, en attente de vos vrais chiffres. La liste ci-dessous dit quoi envoyer.",
                           "ar": "كل بيانات الشركة في هذه المعاينة مؤقتة بانتظار أرقامكم الحقيقية. تبيّن القائمة أدناه ما نحتاجه."},
    "full_list": {"en": "The full list · {n} items", "fr": "La liste complète · {n} points", "ar": "القائمة الكاملة · البنود: {n}"},
    "files_title": {"en": "The files", "fr": "Les fichiers", "ar": "الملفات"},
    "files_lede": {"en": "This portal is a preview: everything can be watched, read and browsed here, and nothing downloads from it.",
                   "fr": "Ce portail est une prévisualisation : tout se regarde, se lit et se parcourt ici, et rien ne s’en télécharge.",
                   "ar": "هذه البوابة للمعاينة: كل شيء يُشاهَد ويُقرأ ويُتصفَّح هنا، ولا يُنزَّل منها شيء."},
    "handover_title": {"en": "The files are handed over once the engagement is confirmed",
                       "fr": "Les fichiers sont remis une fois la mission confirmée", "ar": "تُسلَّم الملفات عند اعتماد التعاقد"},
    "handover_body": {"en": "The video masters, the screen and print PDFs, the vector logo, the 3D elements and images at full size, and the website files.",
                      "fr": "Les masters vidéo, les PDF écran et impression, le logo vectoriel, les éléments 3D et les images en pleine taille, et les fichiers du site.",
                      "ar": "النسخ الأصلية للفيديو، ملفات PDF للشاشة والطباعة، الشعار بصيغة متجهة، العناصر ثلاثية الأبعاد والصور بحجمها الكامل، وملفات الموقع."},
    "contact_line": {"en": "Downloads are enabled by {person}.", "fr": "Les téléchargements sont activés par {person}.",
                     "ar": "يتولّى تفعيل التنزيل: {person}."},
    "call": {"en": "Call", "fr": "Appeler", "ar": "اتصال"},
    "whatsapp": {"en": "WhatsApp", "fr": "WhatsApp", "ar": "واتساب"},
    "email": {"en": "E-mail", "fr": "E-mail", "ar": "البريد"},
    "have_code": {"en": "I have a download code", "fr": "J’ai un code de téléchargement", "ar": "لديّ رمز التنزيل"},
    "footer": {"en": "Prepared by {studio} for {client} · Confidential · {edition}",
               "fr": "Préparé par {studio} pour {client} · Confidentiel · {edition}",
               "ar": "أعدّه {studio} لصالح {client} · سرّي · {edition}"},
    "sign_out": {"en": "Sign out", "fr": "Se déconnecter", "ar": "تسجيل الخروج"},
    "back": {"en": "Back to the preview", "fr": "Retour à la prévisualisation", "ar": "العودة إلى المعاينة"},
    "preview": {"en": "Preview", "fr": "Prévisualisation", "ar": "المعاينة"},
    "reader_sub": {"en": "{n} pages · to read here", "fr": "{n} pages · à lire ici", "ar": "عدد الصفحات: {n} · للقراءة هنا"},
    "page": {"en": "Page", "fr": "Page", "ar": "صفحة"},
    "dl_accepted": {"en": "Download code accepted", "fr": "Code de téléchargement accepté", "ar": "رمز التنزيل مقبول"},
    "dl_title": {"en": "The hand-over files", "fr": "Les fichiers remis", "ar": "ملفات التسليم"},
    "dl_sub": {"en": "Every file in the pack, by deliverable. The website itself is handed over as a repository.",
               "fr": "Tous les fichiers du pack, par livrable. Le site lui-même est remis sous forme de dépôt.",
               "ar": "كل ملف في الحزمة مرتّبًا حسب المخرَج. يُسلَّم الموقع نفسه كمستودع."},
    "documents": {"en": "Documents", "fr": "Documents", "ar": "المستندات"},
    "open_items": {"en": "Open items", "fr": "Points ouverts", "ar": "بنود للتأكيد"},
    "qa_report": {"en": "QA report", "fr": "Rapport de contrôle", "ar": "تقرير الفحص"},
    "copy_deck": {"en": "All copy, every language side by side", "fr": "Tous les textes, langues côte à côte", "ar": "كل النصوص، باللغات جنبًا إلى جنب"},
    "all_renders": {"en": "All Blender elements", "fr": "Tous les éléments Blender", "ar": "كل عناصر Blender"},
    "all_images": {"en": "All images at full size", "fr": "Toutes les images en pleine taille", "ar": "كل الصور بالحجم الكامل"},
    "gate_h1": {"en": "Private delivery portal", "fr": "Portail de livraison privé", "ar": "بوابة التسليم الخاصة"},
    "gate_lede": {"en": "The 3D logo, the company profile, the film and the website, in one place. Enter the access code you were sent.",
                  "fr": "Le logo 3D, la plaquette, le film et le site, au même endroit. Saisissez le code d’accès reçu.",
                  "ar": "الشعار ثلاثي الأبعاد، الملف التعريفي، الفيلم، والموقع في مكان واحد. أدخِلوا رمز الدخول الذي وصلكم."},
    "access_code": {"en": "Access code", "fr": "Code d’accès", "ar": "رمز الدخول"},
    "enter": {"en": "Enter", "fr": "Entrer", "ar": "دخول"},
    "bad_code": {"en": "That code is not right. Check it and try again.", "fr": "Ce code n’est pas le bon. Vérifiez-le et réessayez.",
                 "ar": "الرمز غير صحيح. تحقّقوا منه ثم أعيدوا المحاولة."},
    "fine": {"en": "Confidential material prepared for {client}. Please do not share the link or the code outside your team.",
             "fr": "Contenu confidentiel préparé pour {client}. Merci de ne partager ni le lien ni le code hors de votre équipe.",
             "ar": "محتوى سرّي أُعدّ لصالح {client}. لا تشاركوا الرابط أو الرمز خارج فريقكم."},
    "prepared_by": {"en": "Prepared by", "fr": "Préparé par", "ar": "إعداد"},
    "cap_pack": {"en": "Brand pack", "fr": "Pack de marque", "ar": "حزمة الهوية"},
    "cap_files": {"en": "Hand-over files", "fr": "Fichiers de remise", "ar": "ملفات التسليم"},
    "dl_h1": {"en": "Download the files", "fr": "Télécharger les fichiers", "ar": "تنزيل الملفات"},
    "dl_lede": {"en": "The full preview is open to you. The files themselves are handed over once the engagement is confirmed.",
                "fr": "La prévisualisation complète vous est ouverte. Les fichiers eux-mêmes sont remis une fois la mission confirmée.",
                "ar": "المعاينة مفتوحة لكم كاملة. أما الملفات نفسها فتُسلَّم بعد اعتماد التعاقد."},
    "dl_code": {"en": "Download code", "fr": "Code de téléchargement", "ar": "رمز التنزيل"},
    "unlock": {"en": "Unlock", "fr": "Déverrouiller", "ar": "فتح"},
    "refuse403": {"en": "Download code required.", "fr": "Code de téléchargement requis.", "ar": "رمز التنزيل مطلوب."},
}
# Language names as each interface language writes them ("Arabic version", "Version arabe", "النسخة العربية").
LANG_NAMES = {
    "en": {"en": "English", "fr": "French", "ar": "Arabic", "es": "Spanish", "de": "German", "it": "Italian", "pt": "Portuguese", "tr": "Turkish"},
    "fr": {"en": "anglaise", "fr": "française", "ar": "arabe", "es": "espagnole", "de": "allemande", "it": "italienne", "pt": "portugaise", "tr": "turque"},
    "ar": {"en": "الإنجليزية", "fr": "الفرنسية", "ar": "العربية", "es": "الإسبانية", "de": "الألمانية", "it": "الإيطالية", "pt": "البرتغالية", "tr": "التركية"},
}
NATIVE = {"en": "English", "fr": "Français", "ar": "العربية", "es": "Español", "de": "Deutsch", "it": "Italiano", "pt": "Português",
          "tr": "Türkçe", "he": "עברית", "fa": "فارسی", "ur": "اردو"}


class BuildError(SystemExit):
    pass


def fail(msg: str) -> None:
    raise BuildError(f"error: {msg}")


def size_of(path: Path) -> str:
    n = path.stat().st_size
    return f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{max(1, round(n / 1024))} KB"


def read_env_file(path: Path) -> dict[str, str]:
    """KEY=VALUE lines from a gitignored .env (values are never printed)."""
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def find_git_root(start: Path) -> Path | None:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    return None


def first(*paths: Path) -> Path | None:
    return next((p for p in paths if p and p.exists()), None)


# ───────────────────────── the builder ─────────────────────────

class Hub:
    def __init__(self, cfg: dict, root: Path, hub_dir: Path, out: Path):
        self.cfg, self.root, self.hub, self.deploy = cfg, root, hub_dir, out
        self.pub = out / "public"
        self.langs: list[str] = cfg.get("languages") or []
        if not self.langs:
            fail("hub.config.json needs \"languages\", e.g. [\"fr\", \"en\", \"ar\"]")
        self.rtl = [l for l in self.langs if l in set(cfg.get("rtl") or RTL_LANGS)]
        self.default = cfg.get("default_language") or self.langs[0]
        self.slug = cfg.get("slug") or fail("hub.config.json needs \"slug\"")
        self.client = (cfg.get("client") or {})
        names = self.client.get("name")
        if not names:
            fail("hub.config.json needs client.name (one string or one per language)")
        self.client_name = names if isinstance(names, dict) else {l: names for l in self.langs}
        self.studio_cfg = cfg.get("studio") or {}
        self.studio_name = self.studio_cfg.get("name") or "the studio"
        self.warned: set[str] = set()
        self.dummy = (cfg.get("data_mode") == "dummy")

    # ── text ──
    def warn(self, msg: str) -> None:
        if msg not in self.warned:
            self.warned.add(msg)
            print(f"warning: {msg}", file=sys.stderr)

    def raw(self, key, lang: str) -> str:
        if isinstance(key, dict):
            if lang in key:
                return str(key[lang])
            self.warn(f"a config text has no {lang!r} version; using another language")
            return str(key.get("en") or next(iter(key.values()), ""))
        over = (self.cfg.get("strings") or {}).get(key) or {}
        if lang in over:
            return over[lang]
        table = S[key]
        if lang in table:
            return table[lang]
        self.warn(f"no built-in {lang!r} interface text: add it under \"strings\" in hub.config.json (English used)")
        return table["en"]

    def plain(self, key, lang: str, **kw) -> str:
        args = {k: (v(lang) if callable(v) else self.raw(v, lang) if isinstance(v, dict) else v) for k, v in kw.items()}
        text = self.raw(key, lang)
        return text.format(**args) if args else text

    def T(self, key, raw_kw: dict | None = None, **kw) -> str:
        """The text once per language: <span class="l-xx" lang="xx">. kw values are escaped; raw_kw are not."""
        spans = []
        for lang in self.langs:
            args = {k: html.escape(str(v(lang) if callable(v) else self.raw(v, lang) if isinstance(v, dict) else v)) for k, v in kw.items()}
            for k, v in (raw_kw or {}).items():
                args[k] = v(lang) if callable(v) else v
            text = html.escape(self.raw(key, lang))
            spans.append(f'<span class="l-{lang}" lang="{lang}">{text.format(**args) if args else text}</span>')
        return "".join(spans)

    def lname(self, ui: str, lang: str) -> str:
        return (LANG_NAMES.get(ui) or LANG_NAMES["en"]).get(lang) or NATIVE.get(lang) or lang.upper()

    def client_of(self, lang: str) -> str:
        return self.client_name.get(lang) or self.client_name.get("en") or next(iter(self.client_name.values()))

    # ── files ──
    def put(self, src: Path, dest: str) -> str:
        target = self.pub / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        return "/" + dest

    def thumb(self, src: Path, dest: str, width: int, crop_h: int | None = None, quality: int = 82) -> str:
        """A webp copy no wider than `width` (Pillow), or the file as it is without Pillow."""
        if Image is None or src.suffix.lower() == ".svg":
            if src.suffix.lower() != ".svg":
                self.warn("Pillow is not installed: images are published at full size, not as previews (pip install pillow)")
            return self.put(src, str(Path(dest).with_suffix(src.suffix.lower())).replace("\\", "/"))
        target = self.pub / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            if crop_h:
                im = im.crop((0, 0, im.width, min(im.height, crop_h)))
            if im.width > width:
                im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
            im.save(target, "WEBP", quality=quality, method=6)
        return "/" + dest

    def aspect(self, src: Path, default: float = 3.0) -> float:
        if Image is None or src.suffix.lower() == ".svg":
            return float(self.client.get("logo_aspect") or default)
        with Image.open(src) as im:
            return round(im.width / max(1, im.height), 3)

    def pdf_pages(self, pdf: Path, dest_dir: str, width: int = 1700, quality: int = 80) -> list[tuple[str, int, int]]:
        pages = []
        (self.pub / dest_dir).mkdir(parents=True, exist_ok=True)
        with fitz.open(pdf) as doc:
            for n, pg in enumerate(doc, 1):
                scale = width / pg.rect.width
                pix = pg.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
                if Image is not None:
                    name = f"page-{n:02d}.webp"
                    Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(self.pub / dest_dir / name, "WEBP", quality=quality, method=6)
                else:
                    name = f"page-{n:02d}.png"
                    pix.save(str(self.pub / dest_dir / name))
                pages.append((f"/{dest_dir}/{name}", pix.width, pix.height))
        return pages

    def zip_tree(self, dest: str, entries: list[tuple[Path, str]]) -> str | None:
        entries = [(s, a) for s, a in entries if s.exists()]
        if not entries:
            return None
        target = self.pub / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for src, arc in entries:
                if src.is_dir():
                    for f in sorted(src.rglob("*")):
                        if f.is_file() and "_work" not in f.parts:
                            z.write(f, f"{arc}/{f.relative_to(src).as_posix()}")
                else:
                    z.write(src, arc)
        return "/" + dest

    # ── page parts ──
    def row(self, label: str, note: str, href: str | None) -> str:
        if not href:
            return ""
        if not href.startswith(f"/{FILES}/"):
            fail(f"download row outside /{FILES}/: {href}")
        name = href.rsplit("/", 1)[-1]
        small = f"<small>{note}</small>" if note else ""
        return (f'<li><span class="what">{label}{small}</span><span class="size num" dir="ltr">{size_of(self.pub / href.lstrip("/"))}</span>'
                f'<a class="dl" href="{href}" download="{html.escape(name)}" aria-label="Download {html.escape(name)}">{ICON_DL}</a></li>')

    @staticmethod
    def spec(label: str, note: str = "") -> str:
        small = f"<small>{note}</small>" if note else ""
        return f'<li><span class="what">{label}{small}</span><span class="lock" aria-hidden="true">{ICON_LOCK}</span></li>'

    @staticmethod
    def btn(label: str, href: str, primary: bool = False, icon: str = ICON_OPEN, new_tab: bool = True, cls: str = "") -> str:
        c = " ".join(x for x in ("btn", "primary" if primary else "", cls) if x)
        extra = ' target="_blank" rel="noopener"' if new_tab else ""
        return f'<a class="{c}" href="{href}"{extra}>{icon}{label}</a>'

    @staticmethod
    def head(n: str, anchor: str, title: str, lede: str) -> str:
        return f'<div class="head" id="{anchor}"><span class="n num" dir="ltr">{n}</span><h2>{title}</h2><p>{lede}</p></div>'

    def style(self) -> str:
        c = self.cfg.get("colors") or {}
        metal = c.get("metal") or []
        vals = {"--stage": c.get("stage"), "--stage-2": c.get("stage_2"), "--stage-ink": c.get("stage_ink"),
                "--stage-muted": c.get("stage_muted"), "--on-metal": c.get("on_metal")}
        for i, v in enumerate(metal[:3], 1):
            vals[f"--metal-{i}"] = v
        decl = []
        for k, v in vals.items():
            if v:
                if not HEX.match(str(v)):
                    fail(f"colors: {v!r} is not a hex colour")
                decl.append(f"{k}:{v}")
        fonts = self.cfg.get("fonts") or {}
        for role in ("display", "body"):
            fam = fonts.get(role)
            if fam:
                if not FONT_LIST.match(fam):
                    fail(f"fonts.{role}: {fam!r} has characters a font list cannot have")
                decl.append(f"--{role}:{fam}, system-ui, sans-serif")
        decl.append(f'--client-mask:url("{self.logo_mono}")')
        decl.append(f"--client-aspect:{self.logo_aspect}")
        langs = "".join(f'html:not([data-lang="{l}"]) .l-{l}{{display:none!important}}' for l in self.langs)
        return f"<style>:root{{{';'.join(decl)}}}{langs}</style>"

    def prepaint(self) -> str:
        return ("<script>(function(){var r=document.documentElement,L=" + json.dumps(self.langs) + ",R=" + json.dumps(self.rtl) + ";"
                "try{var t=localStorage.getItem('hub-theme'),l=localStorage.getItem('hub-lang');"
                "if(t==='dark'||t==='light')r.setAttribute('data-theme',t);"
                "if(L.indexOf(l)>=0){r.setAttribute('data-lang',l);r.setAttribute('lang',l);r.setAttribute('dir',R.indexOf(l)>=0?'rtl':'ltr');}"
                "}catch(e){}})();</script>")

    def tools(self) -> str:
        langs = ""
        if len(self.langs) > 1:
            langs = "".join(f'<button class="tool" type="button" data-act="lang" data-to="{l}" aria-label="{html.escape(NATIVE.get(l, l))}">{l.upper()}</button>'
                            for l in self.langs)
        return f'<div class="tools">{langs}<button class="tool" type="button" data-act="theme" aria-label="Switch theme">{ICON_SUN}{ICON_MOON}</button></div>'

    def studio_img(self, h: int = 30) -> str:
        return f'<img class="logo-studio" src="{self.studio_logo}" height="{h}" alt="{html.escape(self.studio_name)}">'

    def doc(self, title_key, body: str, body_class: str = "", **kw) -> str:
        d = self.default
        metas = "".join(f'<meta name="title-{l}" content="{html.escape(self.plain(title_key, l, **kw))}">' for l in self.langs)
        fonts = f'<link rel="stylesheet" href="{ASSETS}/fonts/fonts.css">' if self.has_fonts else ""
        icon = f'<link rel="icon" href="{self.favicon}">' if self.favicon else ""
        cls = f' class="{body_class}"' if body_class else ""
        return f"""<!doctype html>
<html lang="{d}" dir="{'rtl' if d in self.rtl else 'ltr'}" data-lang="{d}" data-theme="light" data-langs="{' '.join(self.langs)}" data-rtl="{' '.join(self.rtl)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive">
{metas}
<title>{html.escape(self.plain(title_key, d, **kw))}</title>
{icon}
{self.prepaint()}
{fonts}
<link rel="stylesheet" href="{ASSETS}/hub.css">
{self.style()}
</head>
<body{cls}>
{body}
<script src="{ASSETS}/guard.js"></script>
<script src="{ASSETS}/hub.js"></script>
</body>
</html>
"""

    def page(self, title_key, nav: str, main: str, **kw) -> str:
        edition = self.cfg.get("edition") or {l: str(date.today().year) for l in self.langs}
        body = f"""<header class="bar"><div class="wrap bar-in">
  <a class="lockup" href="/" aria-label="{html.escape(self.studio_name)} × {html.escape(self.client_of(self.default))}">
    {self.studio_img()}<span class="x" aria-hidden="true">×</span><span class="logo-client" role="img" aria-label="{html.escape(self.client_of(self.default))}"></span>
  </a>
  <nav class="nav" aria-label="Sections">{nav}</nav>
  {self.tools()}
</div></header>
{main}
<footer><div class="wrap foot">
  {self.studio_img(26)}
  <span>{self.T("footer", studio=self.studio_name, client=self.client_of, edition=edition)}</span>
  <a class="push" href="/_gate/logout">{self.T("sign_out")}</a>
</div></footer>"""
        return self.doc(title_key, body, client=self.client_of, **kw)

    def contact_buttons(self) -> str:
        c = self.cfg.get("contact") or {}
        out = []
        if c.get("phone"):
            digits = re.sub(r"[^\d+]", "", c["phone"])
            out.append(f'<a class="btn" href="tel:{digits}"><span dir="ltr" class="nowrap">{html.escape(c["phone"])}</span></a>')
        if c.get("whatsapp"):
            out.append(f'<a class="btn" href="https://wa.me/{re.sub(r"[^0-9]", "", c["whatsapp"])}" target="_blank" rel="noopener">{self.T("whatsapp")}</a>')
        if c.get("email"):
            out.append(f'<a class="btn" href="mailto:{html.escape(c["email"])}"><span dir="ltr">{html.escape(c["email"])}</span></a>')
        return "".join(out)

    def contact_line(self) -> str:
        c = self.cfg.get("contact") or {}
        person = c.get("person")
        if not person:
            return ""
        return self.T("contact_line", raw_kw={"person": lambda l: f"<bdi>{html.escape(self.raw(person, l) if isinstance(person, dict) else person)}</bdi>"})

    # ───────────────────────── discovery: what exists in the pack ─────────────────────────
    def discover(self) -> dict:
        R, slug = self.root, self.slug
        brand, bumper, video, prof_dir = R / "01-brand", R / "04-blender" / "bumper", R / "06-video", R / "05-company-profile"
        plan: dict = {}

        main = sorted(p for p in bumper.glob(f"{slug}-bumper-*p.mp4") if re.search(r"-\d+p\.mp4$", p.name)) if bumper.is_dir() else []
        if main:
            m = main[-1]
            plan["bumper"] = {k: v for k, v in {
                "mp4": m, "silent": first(m.with_name(m.stem + "-silent.mp4")),
                "loop_mp4": first(bumper / f"{slug}-bumper-loop.mp4"), "loop_webm": first(bumper / f"{slug}-bumper-loop.webm"),
                "alpha": first(bumper / f"{slug}-bumper-alpha.mov"), "poster": first(bumper / "poster.jpg", bumper / "poster.png"),
                "endcard": first(bumper / "endcard.png")}.items() if v}

        films = {}
        for l in self.langs:
            web = video / "web"
            mp4 = first(web / f"{slug}-brand-film-{l}.mp4")
            if not mp4:
                continue
            films[l] = {k: v for k, v in {
                "mp4": mp4, "webm": first(web / f"{slug}-brand-film-{l}.webm"), "vtt": first(web / f"{slug}-brand-film-{l}.vtt"),
                "srt": first(web / f"{slug}-brand-film-{l}.srt"),
                "poster": first(web / f"poster-{l}.jpg", web / f"{slug}-brand-film-poster-{l}.jpg", video / "poster.jpg"),
                "master": next(iter(sorted(video.glob(f"*-Brand-Film-{l.upper()}.mp4"))), None)}.items() if v}
        if films:
            plan["film"] = films

        profiles = {}
        if prof_dir.is_dir():
            for l in self.langs:
                tag = l.upper()
                screens = sorted(prof_dir.glob(f"*-Company-Profile-{tag}.new.pdf")) + sorted(prof_dir.glob(f"*-Company-Profile-{tag}.pdf"))
                if not screens:
                    continue
                prints = sorted(p for p in prof_dir.rglob(f"*-{tag}*.pdf") if "print" in p.name.lower() or "print" in p.parent.name.lower())
                profiles[l] = {"pdf": screens[0], "print": prints[0] if prints else None}
        if profiles:
            plan["profile"] = profiles

        site = R / "07-website"
        if (site / "index.html").exists():
            pages = [p for p in site.rglob("*.html") if not (set(p.relative_to(site).parts) & SITE_SKIP) and p.name != "404.html"]
            plan["website"] = {"dir": site, "pages": len(pages),
                               "shots": {l: s for l in self.langs if (s := first(R / "08-qa" / "site" / f"home-{l}-1440x900.png"))}}

        svgs = sorted((brand / "svg").glob("*.svg")) if (brand / "svg").is_dir() else []
        pngs = sorted((brand / "png").glob("*.png")) if (brand / "png").is_dir() else []
        if svgs or pngs:
            plan["brand"] = {"svg": svgs, "png": pngs, "guide": first(brand / "BRAND.md")}

        renders = sorted(p for p in (R / "04-blender" / "renders").glob("*.png") if not p.name.startswith("_")) \
            if (R / "04-blender" / "renders").is_dir() else []
        ai = []
        man = R / "03-ai-images" / "manifest.json"
        if man.exists():
            for item in json.loads(man.read_text(encoding="utf-8")).get("images", []):
                f = item.get("files") or {}
                src = first(*(R / "03-ai-images" / f[k] for k in ("webp1280", "webp", "full", "original") if f.get(k)))
                if src:
                    ai.append({"id": item["id"], "src": src, "full": first(R / "03-ai-images" / f.get("full", "-")),
                               "wide": item.get("aspect") == "16:9", "alt": item.get("alt") or {}})
        if renders or ai:
            plan["imagery"] = {"renders": renders[:24], "ai": ai}

        plan["docs"] = {k: v for k, v in {"open_items": first(R / "OPEN-ITEMS.md"), "qa": first(R / "08-qa" / "QA-REPORT.md"),
                                          "copy_deck": first(R / "02-copy" / "copy-deck.md")}.items() if v}
        return plan

    # ───────────────────────── build ─────────────────────────
    def build(self, plan: dict, make_zips: bool) -> dict:
        if self.deploy.exists():
            shutil.rmtree(self.deploy)
        shutil.copytree(self.hub / "assets", self.pub / "_gate" / "assets")
        img = "_gate/assets/img"

        # Logos the gate and the bar need (public path): raster copies only. The vector logo is part of
        # the hand-over and is served behind the download code.
        on_dark = self.root / (self.client.get("logo_on_dark") or "-")
        mono = self.root / (self.client.get("logo_mono") or "-")
        for p, key in ((on_dark, "logo_on_dark"), (mono, "logo_mono")):
            if not p.is_file():
                fail(f"client.{key} not found: {p} (a PNG from 01-brand/png/ is expected)")
            if p.suffix.lower() == ".svg" and not self.client.get("allow_public_vector_logo"):
                fail(f"client.{key} is an SVG: give a PNG, because /_gate/ is public and the vector logo is a hand-over file "
                     "(or set client.allow_public_vector_logo to true)")
        self.logo_on_dark = self.thumb(on_dark, f"{img}/client-on-dark.webp", 900, quality=90)
        self.logo_mono = self.thumb(mono, f"{img}/client-mono.webp", 900, quality=90)
        self.logo_aspect = self.aspect(mono)
        studio_logo = self.hub / (self.studio_cfg.get("logo") or "assets/studio-logo.svg")
        if not studio_logo.is_file():
            fail(f"studio.logo not found: {studio_logo}")
        self.studio_logo = self.put(studio_logo, f"{img}/studio-logo{studio_logo.suffix.lower()}")
        fav = self.root / self.client["favicon"] if self.client.get("favicon") else None
        self.favicon = self.put(fav, f"{img}/favicon{fav.suffix.lower()}") if fav and fav.is_file() else ""

        # Brand fonts (the brand agent downloads OFL / Apache fonts with their licences into 01-brand/fonts).
        fonts_css = self.root / (self.cfg.get("fonts", {}).get("css") or "01-brand/fonts/fonts.css")
        self.has_fonts = fonts_css.is_file()
        if self.has_fonts:
            fdir = self.pub / "_gate" / "assets" / "fonts"
            fdir.mkdir(parents=True, exist_ok=True)
            css = fonts_css.read_text(encoding="utf-8")
            for ref in set(re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", css)):
                src = (fonts_css.parent / ref).resolve()
                if src.suffix.lower() in (".woff2", ".woff", ".ttf", ".otf") and src.is_file():
                    shutil.copy2(src, fdir / src.name)
                    css = css.replace(ref, src.name)
            (fdir / "fonts.css").write_text(css, encoding="utf-8")
            # The licences travel with the fonts (SIL OFL and Apache 2.0 both require it).
            for lic in sorted(fonts_css.parent.rglob("*")):
                if lic.is_file() and re.match(r"(OFL|LICEN[CS]E)", lic.name, re.I):
                    tag = "" if lic.parent == fonts_css.parent else lic.parent.name + "-"
                    shutil.copy2(lic, fdir / f"{tag}{lic.stem}.txt")

        sections: list[tuple[str, str, str]] = []   # (anchor, nav key, html)
        dl_cards: list[str] = []
        facts: list[str] = []
        n = lambda: f"{len(sections) + 1:02d}"
        T, langs = self.T, self.langs

        # ── bumper ──
        b = plan.get("bumper")
        hero_media = f'<div class="logo-only"><img src="{self.logo_on_dark}" alt="" draggable="false"></div>'
        if b:
            v = {k: self.put(p, f"media/bumper/{p.name}") for k, p in b.items() if k in ("mp4", "loop_mp4", "loop_webm", "poster")}
            d = {k: self.put(p, f"{FILES}/bumper/{p.name}") for k, p in b.items() if k != "poster"}
            if v.get("loop_mp4") or v.get("loop_webm"):
                srcs = "".join(f'<source src="{v[k]}" type="video/{t}">' for k, t in (("loop_webm", "webm"), ("loop_mp4", "mp4")) if v.get(k))
                hero_media = f'<video autoplay muted loop playsinline poster="{v.get("poster", "")}" aria-hidden="true">{srcs}</video>'
            rows = [(T("with_sound"), "MP4", "mp4"), (T("silent"), "MP4", "silent"), (T("web_loop"), "MP4 · WebM", "loop_mp4"),
                    (T("alpha"), "ProRes 4444 · MOV", "alpha"), (T("endcard"), "PNG", "endcard")]
            sections.append(("bumper", "nav_bumper", f"""{self.head(n(), "bumper", T("bumper_title"), T("bumper_lede"))}
  <div class="split">
    <article class="card"><div class="player"><video controls controlslist="nodownload noremoteplayback" disableremoteplayback preload="metadata" playsinline poster="{v.get('poster', '')}">
      <source src="{v['mp4']}" type="video/mp4"></video></div></article>
    <article class="card"><div class="card-b"><h3>{T("in_handover")}</h3><ul class="files">{''.join(self.spec(a, b_) for a, b_, k in rows if k in d)}</ul></div></article>
  </div>"""))
            dl_cards.append(self.dl_card(T("bumper_title"), [self.row(a, b_, d.get(k)) for a, b_, k in rows]))

        # ── film ──
        films = plan.get("film") or {}
        if films:
            cards = []
            for l, f in films.items():
                v = {k: self.put(p, f"media/film/{p.name}") for k, p in f.items() if k in ("mp4", "webm", "vtt", "poster") and p}
                d = {k: self.put(p, f"{FILES}/film/{p.name}") for k, p in f.items() if k in ("mp4", "srt", "master") and p}
                track = f'<track kind="captions" srclang="{l}" label="{html.escape(NATIVE.get(l, l))}" src="{v["vtt"]}">' if v.get("vtt") else ""
                webm = f'<source src="{v["webm"]}" type="video/webm">' if v.get("webm") else ""
                title = T("version", lang=lambda ui, l=l: self.lname(ui, l))
                rows = [(T("master"), T("high_bitrate"), "master"), (T("web_copy"), "MP4", "mp4"), (T("captions"), "SRT", "srt")]
                cards.append(f"""<article class="card">
      <div class="player"><video controls controlslist="nodownload noremoteplayback" disableremoteplayback preload="none" playsinline poster="{v.get('poster', '')}">
        <source src="{v['mp4']}" type="video/mp4">{webm}{track}</video></div>
      <div class="card-b"><h3>{title}</h3><ul class="files">{''.join(self.spec(a, b_) for a, b_, k in rows if k in d)}</ul></div></article>""")
                dl_cards.append(self.dl_card(f'{T("film_title")} · {html.escape(l.upper())}', [self.row(a, b_, d.get(k)) for a, b_, k in rows]))
            sections.append(("film", "nav_film", f'{self.head(n(), "film", T("film_title"), T("film_lede"))}<div class="grid-2">{"".join(cards)}</div>'))

        # ── profile ──
        profiles = plan.get("profile") or {}
        readers = {}
        if profiles:
            cards, page_counts = [], []
            for l, p in profiles.items():
                d = {"pdf": self.put(p["pdf"], f"{FILES}/profile/{p['pdf'].name.replace('.new.pdf', '.pdf')}")}
                if p.get("print"):
                    d["print"] = self.put(p["print"], f"{FILES}/profile/{p['print'].name}")
                title = T("version", lang=lambda ui, l=l: self.lname(ui, l))
                rows = [(T("screen_version"), "PDF · A4", "pdf"), (T("print_version"), T("with_bleed"), "print")]
                read = ""
                cover = ""
                if fitz is not None:
                    pages = self.pdf_pages(p["pdf"], f"media/profile/{l}")
                    readers[l] = pages
                    page_counts.append(len(pages))
                    cover = f'<a class="shot page" href="/profile/{l}/"><img src="{pages[0][0]}" alt="" loading="lazy" draggable="false"></a>'
                    read = f'<div class="btns">{self.btn(T("read_pages"), f"/profile/{l}/", primary=True, new_tab=False)}</div>'
                    sub = f'<p class="sub">{T("profile_sub", n=len(pages))}</p>'
                else:
                    self.warn("PyMuPDF is not installed: the profile reader is left out (pip install pymupdf)")
                    sub = ""
                cards.append(f"""<article class="card">{cover}<div class="card-b"><h3>{title}</h3>{sub}{read}
        <ul class="files">{''.join(self.spec(a, b_) for a, b_, k in rows if k in d)}</ul></div></article>""")
                dl_cards.append(self.dl_card(f'{T("profile_title")} · {html.escape(l.upper())}', [self.row(a, b_, d.get(k)) for a, b_, k in rows]))
            sections.append(("profile", "nav_profile", f'{self.head(n(), "profile", T("profile_title"), T("profile_lede"))}<div class="grid-2">{"".join(cards)}</div>'))
            if page_counts:
                facts.append(T("fact_profile_pages", n=max(page_counts)))

        # ── website ── (served from /website/ behind the same gate; made view-only)
        w = plan.get("website")
        if w:
            site = w["dir"]
            shutil.copytree(site, self.pub / "website",
                            ignore=lambda d_, names: [x for x in names if x in SITE_SKIP or x == ".env"])
            pdf_link = re.compile(r'href="([^"]*?)([^"/]*?)-([A-Za-z]{2})\.pdf"(\s+download(?:="[^"]*")?)?', re.I)

            def relink(m: re.Match) -> str:
                l = m.group(3).lower()
                return f'href="/profile/{l}/"' if l in readers else 'href="#" data-removed="pdf"'
            for f in (self.pub / "website").rglob("*.html"):
                text = pdf_link.sub(relink, f.read_text(encoding="utf-8"))
                text = re.sub(r'href="[^"]*\.zip"', 'href="#" data-removed="zip"', text)
                text = text.replace("</body>", f'<script src="{ASSETS}/guard.js"></script>\n</body>', 1)
                f.write_text(text, encoding="utf-8")
            shots = {l: self.thumb(s, f"media/site/home-{l}.webp", 1440, crop_h=900, quality=84) for l, s in w["shots"].items()}
            shot_html = "".join(f'<a class="shot l-{l}" href="/website/{"" if i == 0 else l + "/"}" target="_blank" rel="noopener">'
                                f'<img src="{shots[l]}" alt="" loading="lazy" draggable="false"></a>'
                                for i, l in enumerate(langs) if l in shots)
            site_btns = "".join(self.btn(html.escape(NATIVE.get(l, l.upper())), "/website/" if i == 0 else f"/website/{l}/", primary=(i == 0))
                                for i, l in enumerate(langs) if i == 0 or (self.pub / "website" / l).is_dir())
            sections.append(("website", "nav_website", f"""{self.head(n(), "website", T("site_title"), T("site_lede", n=w["pages"]))}
  <div class="split">
    <article class="card">{shot_html or '<div class="card-b"></div>'}</article>
    <article class="card"><div class="card-b"><h3>{T("open_site")}</h3><p class="sub">{T("new_tab")}</p>
      <div class="btns">{site_btns}</div><p class="note">{T("form_note")}</p></div></article>
  </div>"""))
            facts.append(T("fact_site_pages", n=w["pages"]))

        # ── brand kit ──
        br = plan.get("brand")
        zips = {}
        if br:
            d = {}
            for s in br["svg"][:6]:
                d[f"svg:{s.name}"] = self.put(s, f"{FILES}/brand/{s.name}")
            if br["png"]:
                biggest = max(br["png"], key=lambda p: p.stat().st_size)
                d["png"] = self.put(biggest, f"{FILES}/brand/{biggest.name}")
            if br.get("guide"):
                d["guide"] = self.put(br["guide"], f"{FILES}/docs/BRAND.md")
            if make_zips:
                bd = self.root / "01-brand"
                zips["kit"] = self.zip_tree(f"{FILES}/{self.slug}-brand-kit.zip", [
                    (bd / x, x) for x in ("svg", "png", "favicon", "og", "backgrounds", "fonts", "tokens.json", "tokens.css", "BRAND.md")])
            sw = (self.cfg.get("colors") or {}).get("swatches") or []
            swatches = "".join(f'<div class="sw"><i style="background:{c}"></i><span>{html.escape(name)} {c}</span></div>'
                               for c, name in sw if HEX.match(c))
            specs = [self.spec(T("whole_kit"), T("kit_note")) if zips.get("kit") else "",
                     self.spec(T("logo_vectors"), "SVG") if br["svg"] else "", self.spec(T("logo_raster"), "PNG") if br["png"] else "",
                     self.spec(T("usage_guide"), "Markdown") if br.get("guide") else ""]
            sections.append(("brand", "nav_brand", f"""{self.head(n(), "brand", T("brand_title"), T("brand_lede"))}
  <div class="split">
    <div><div class="plates">
        <div class="plate dark"><img src="{self.logo_on_dark}" alt="" loading="lazy" draggable="false"></div>
        <div class="plate light"><span class="logo-client" role="img" aria-label="{html.escape(self.client_of(self.default))}"></span></div>
      </div><div class="swatches">{swatches}</div></div>
    <article class="card"><div class="card-b"><h3>{T("in_handover")}</h3><ul class="files">{''.join(specs)}</ul></div></article>
  </div>"""))
            dl_cards.append(self.dl_card(T("brand_title"), [self.row(T("whole_kit"), T("kit_note"), zips.get("kit"))]
                                         + [self.row(html.escape(k[4:]), "SVG", h) for k, h in d.items() if k.startswith("svg:")]
                                         + [self.row(T("logo_raster"), "PNG", d.get("png")), self.row(T("usage_guide"), "Markdown", d.get("guide"))]))

        # ── imagery ──
        im = plan.get("imagery")
        if im:
            tiles_3d = "".join(
                f'<button type="button" class="tile{" wide" if i == 0 else ""}" data-zoom="{self.thumb(r, f"media/3d/view/{r.stem}.webp", 1280, quality=84)}">'
                f'<img src="{self.thumb(r, f"media/3d/thumb/{r.stem}.webp", 640, quality=86)}" alt="{html.escape(r.stem)}" loading="lazy" draggable="false"></button>'
                for i, r in enumerate(im["renders"]))
            tiles_ai = ""
            for i, a in enumerate(im["ai"]):
                view = self.thumb(a["src"], f"media/ai/view/{a['id']}.webp", 1280, quality=80)
                th = self.thumb(a["src"], f"media/ai/thumb/{a['id']}.webp", 720)
                alts = "".join(f'<img class="l-{l}" src="{th}" alt="{html.escape(str(a["alt"].get(l, "")))}" loading="lazy" draggable="false">' for l in langs)
                tiles_ai += f'<button type="button" class="tile{" wide" if a["wide"] and i % 5 == 0 else ""}" data-zoom="{view}">{alts}</button>'
            parts = [self.head(n(), "imagery", T("imagery_title"), T("imagery_lede"))]
            if tiles_3d:
                parts.append(f'<div class="gallery-head"><h3>{T("from_blender")}</h3><span>{T("count", n=len(im["renders"]))}</span></div><div class="gallery contain">{tiles_3d}</div>')
            if tiles_ai:
                parts.append(f'<div class="gallery-head"><h3>{T("generated")}</h3><span>{T("count", n=len(im["ai"]))}</span></div><div class="gallery">{tiles_ai}</div>')
            sections.append(("imagery", "nav_imagery", "".join(parts)))
            if make_zips:
                zips["3d"] = self.zip_tree(f"{FILES}/{self.slug}-3d-stills.zip", [(r, r.name) for r in im["renders"]])
                zips["ai"] = self.zip_tree(f"{FILES}/{self.slug}-ai-images.zip", [(a["full"], a["full"].name) for a in im["ai"] if a.get("full")])
            dl_cards.append(self.dl_card(T("imagery_title"), [self.row(T("all_renders"), "ZIP · PNG", zips.get("3d")),
                                                               self.row(T("all_images"), "ZIP", zips.get("ai"))]))

        # ── to confirm ──
        docs = plan.get("docs") or {}
        confirm = self.cfg.get("confirm") or []
        open_text = docs["open_items"].read_text(encoding="utf-8") if docs.get("open_items") else ""
        open_count = len(re.findall(r"^\s*\d+\. ", open_text, flags=re.M)) or len(re.findall(r"^\s*- ", open_text, flags=re.M))
        if confirm or open_text:
            items = "".join(f"<li><b>{T(c['title'])}</b><span class=\"d\">{T(c['body'])}</span></li>" for c in confirm)
            more = (f'<div class="btns" style="margin-top:22px">{self.btn(T("full_list", n=open_count), "/docs/open-items.html", primary=True, new_tab=False)}</div>'
                    if open_text else "")
            lede = T("confirm_lede_dummy" if self.dummy else "confirm_lede")
            sections.append(("confirm", "nav_confirm", f'{self.head(n(), "confirm", T("confirm_title"), lede)}<ol class="todo">{items}</ol>{more}'))
        d = {k: self.put(p, f"{FILES}/docs/{p.name}") for k, p in docs.items()}
        dl_cards.append(self.dl_card(T("documents"), [self.row(T("copy_deck"), "Markdown", d.get("copy_deck")),
                                                      self.row(T("open_items"), "Markdown", d.get("open_items")),
                                                      self.row(T("qa_report"), "Markdown", d.get("qa"))]))

        # ── files (hand-over) ──
        dl_enabled = bool(os.environ.get("HUB_DOWNLOAD_CODE"))
        have_code = f'<a class="btn ghost" href="/downloads/">{ICON_LOCK}{T("have_code")}</a>' if dl_enabled else ""
        sections.append(("files", "nav_files", f"""{self.head(n(), "files", T("files_title"), T("files_lede"))}
  <div class="handover">
    <div><h3>{T("handover_title")}</h3><p>{T("handover_body")}</p><p class="contact">{self.contact_line()}</p></div>
    <div class="btns stack">{self.contact_buttons()}{have_code}</div>
  </div>"""))

        # ───────────── hub page ─────────────
        locked = ' class="locked"'
        nav = "".join(f'<a{locked if a == "files" else ""} href="#{a}">{ICON_LOCK if a == "files" else ""}{T(k)}</a>'
                      for a, k, _ in sections)
        delivered = sum(1 for k in ("bumper", "film", "profile", "website", "brand") if plan.get(k))
        facts = [T("fact_deliverables", n=delivered), T("fact_languages", n=len(langs))] + facts + \
                [T("fact_dummy") if self.dummy else "", T("fact_preview")]
        facts_html = "".join(f'<span class="fact">{f}</span>' for f in facts if f)
        blocks = "".join(f'<section class="block"><div class="wrap">{h}</div></section>' for _, _, h in sections)
        main = f"""<main>
<section class="hero"><div class="wrap">
  <span class="eyebrow">{T("eyebrow")}</span>
  <h1>{T("hero_title", client=self.client_of)}</h1>
  <p class="lede">{T("hero_lede")}</p>
  <div class="facts">{facts_html}</div>
  <div class="stage">{hero_media}</div>
</div></section>
{blocks}
</main>"""
        (self.pub / "index.html").write_text(self.page("page_title", nav, main), encoding="utf-8")

        back = f'<a href="/">{T("preview")}</a>'
        # ───────────── profile readers ─────────────
        for l, pages in readers.items():
            figs = "".join(f'<figure><img src="{src}" width="{w_}" height="{h_}" alt="{self.plain("page", l)} {i}" '
                           f'loading="{"eager" if i <= 2 else "lazy"}" draggable="false"><figcaption class="num" dir="ltr">{i:02d} / {len(pages):02d}</figcaption></figure>'
                           for i, (src, w_, h_) in enumerate(pages, 1))
            others = "".join(self.btn(T("version", lang=lambda ui, o=o: self.lname(ui, o)), f"/profile/{o}/", new_tab=False) for o in readers if o != l)
            main = f"""<main><div class="wrap reader">
  <h1>{T("profile_title")} · {html.escape(l.upper())}</h1>
  <p class="sub">{T("reader_sub", n=len(pages))}</p>
  <div class="btns">{others}{self.btn(T("back"), "/#profile", new_tab=False)}</div>
  <div class="pages" dir="{'rtl' if l in self.rtl else 'ltr'}">{figs}</div>
</div></main>"""
            target = self.pub / "profile" / l / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(self.page("page_title", back, main), encoding="utf-8")

        # ───────────── open items ─────────────
        if open_text:
            (self.pub / "docs").mkdir(parents=True, exist_ok=True)
            main = f'<main><div class="wrap doc" dir="auto"><p><a href="/">← {T("back")}</a></p>{md_to_html(open_text)}</div></main>'
            (self.pub / "docs" / "open-items.html").write_text(self.page("page_title", back, main), encoding="utf-8")

        # ───────────── downloads page (download level) ─────────────
        main = f"""<main><div class="wrap reader">
  <span class="unlocked">{ICON_CHECK}{T("dl_accepted")}</span>
  <h1 style="margin-top:14px">{T("dl_title")}</h1>
  <p class="sub">{T("dl_sub")}</p>
  <div class="dl-grid">{"".join(c for c in dl_cards if c)}</div>
</div></main>"""
        (self.pub / "downloads").mkdir(parents=True, exist_ok=True)
        (self.pub / "downloads" / "index.html").write_text(self.page("page_title", back, main), encoding="utf-8")

        # ───────────── the two sign-in pages ─────────────
        self.gate_pages(dl_enabled)
        (self.pub / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
        return {"sections": [a for a, _, _ in sections], "dl_enabled": dl_enabled}

    def dl_card(self, title: str, rows: list[str]) -> str:
        rows = [r for r in rows if r]
        return f'<article class="card"><div class="card-b"><h3>{title}</h3><ul class="files">{"".join(rows)}</ul></div></article>' if rows else ""

    def gate_pages(self, dl_enabled: bool) -> None:
        T = self.T
        top = f'<div class="g-top">{self.tools()}</div>'
        by = f'<div class="g-by">{T("prepared_by")} {self.studio_img()}</div>'
        stage = lambda cap: (f'<div class="g-stage"><img class="g-client" src="{self.logo_on_dark}" width="340" alt="{html.escape(self.client_of(self.default))}">'
                             f'<div class="cap">{T(cap)}</div></div>')
        fine = f'<p class="g-fine">{T("fine", client=self.client_of)}</p>'
        field = lambda label, button: (f'<label for="code">{T(label)}</label><div class="g-field">'
                                       f'<input id="code" name="code" type="password" autocapitalize="off" spellcheck="false" required autofocus aria-describedby="err">'
                                       f'<button class="btn primary" type="submit">{T(button)}</button></div>'
                                       f'<p class="g-err" id="err" role="alert">{T("bad_code")}</p>')
        foot = f'<p class="g-foot"><span dir="ltr">© {date.today().year} {html.escape(self.studio_name)}</span></p>'
        login = f"""{top}
<main class="g-main"><div class="g-card">{stage("cap_pack")}
  <div class="g-form" id="panel">{by}
    <h1>{T("gate_h1")}</h1><p class="lede">{T("gate_lede")}</p>
    <form method="post" action="/_gate/login" autocomplete="off"><input type="hidden" name="next" id="next" value="/">{field("access_code", "enter")}</form>
    {fine}
  </div></div></main>
{foot}"""
        contact = self.contact_buttons()
        contact_box = (f'<div class="g-contact"><p>{self.contact_line()}</p><div class="g-contact-row">{contact}</div></div>'
                       if contact or self.contact_line() else "")
        form = (f'<form method="post" action="/_gate/unlock" autocomplete="off"><input type="hidden" name="next" id="next" value="/downloads/">'
                f'{field("dl_code", "unlock")}</form>') if dl_enabled else ""
        unlock = f"""{top}
<main class="g-main"><div class="g-card">{stage("cap_files")}
  <div class="g-form" id="panel">{by}
    <h1>{T("dl_h1")}</h1><p class="lede">{T("dl_lede")}</p>
    {contact_box}{form}
    <p class="g-back"><a href="/">{T("back")}</a></p>
    {fine}
  </div></div></main>
{foot}"""
        (self.pub / "_gate").mkdir(parents=True, exist_ok=True)
        (self.pub / "_gate" / "index.html").write_text(self.doc("gate_title", login, "gate", client=self.client_of), encoding="utf-8")
        (self.pub / "_gate" / "downloads").mkdir(parents=True, exist_ok=True)
        (self.pub / "_gate" / "downloads" / "index.html").write_text(self.doc("dl_gate_title", unlock, "gate", client=self.client_of), encoding="utf-8")


# ───────────────────────── open items (markdown → html) ─────────────────────────

def inline(md: str) -> str:
    s = html.escape(md, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)


def md_to_html(text: str) -> str:
    out, in_list = [], False
    for raw in text.splitlines():
        line = raw.rstrip()
        bullet = re.match(r"^\s*- (.*)", line)
        if in_list and not bullet:
            out.append("</ul>")
            in_list = False
        if not line or line == "---":
            continue
        if line.startswith("### "):
            out.append(f"<h3>{inline(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif bullet:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(bullet.group(1))}</li>")
        elif m := re.match(r"^(\d+)\. (.*)", line):
            out.append(f'<p><b class="num">{m.group(1)}.</b> {inline(m.group(2))}</p>')
        else:
            out.append(f"<p>{inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


# ───────────────────────── gate config, netlify.toml, guards ─────────────────────────

def norm_code(code: str) -> str:
    return code.strip().lower()


def write_gate(deploy: Path, hub_dir: Path, view: str, download: str, iterations: int, new_salt: bool, refuse: str) -> None:
    salt_file = hub_dir / ".gate-salt"
    if new_salt or not salt_file.exists():
        salt_file.write_text(secrets.token_hex(16) + "\n", encoding="utf-8")
    salt = salt_file.read_text(encoding="utf-8").strip()
    h = lambda c: hashlib.pbkdf2_hmac("sha256", c.encode("utf-8"), bytes.fromhex(salt), iterations, 32).hex() if c else ""
    cfg = {"salt": salt, "iterations": iterations, "view": h(view), "download": h(download), "refuse403": refuse}
    (deploy / "netlify" / "edge-functions").mkdir(parents=True, exist_ok=True)
    shutil.copy2(hub_dir / "gate" / "gate.js", deploy / "netlify" / "edge-functions" / "gate.js")
    (deploy / "netlify" / "gate-config.js").write_text(
        f"// Written by build.py on {date.today().isoformat()}. Salted PBKDF2-SHA256 hashes only; the codes are not in this file.\n"
        f"// Not served: it sits outside the publish folder. Regenerate with build.py, never edit by hand.\n"
        f"export default {json.dumps(cfg, ensure_ascii=False)};\n", encoding="utf-8")


def write_toml(deploy: Path, hub_dir: Path) -> str:
    template = (hub_dir / "netlify.toml.template").read_text(encoding="utf-8")
    git_root = find_git_root(deploy.parent)
    if git_root:
        rel = deploy.resolve().relative_to(git_root.resolve()).as_posix()
        base = f'  base = "{rel}"   # relative to the git root ({git_root.name}); Netlify resolves publish from there'
    else:
        base = "  # no git repository above this folder: the folder you deploy from is the base"
    (deploy / "netlify.toml").write_text(template.replace("{{BASE_LINE}}", base), encoding="utf-8")
    return base.strip()


def guards(pub: Path, codes: list[str]) -> None:
    stray = [f for f in pub.rglob("*") if f.is_file() and f.suffix.lower() in LOCKED_EXT
             and not f.relative_to(pub).as_posix().startswith(FILES + "/")]
    if stray:
        fail("files outside /downloads/files/: " + ", ".join(f.relative_to(pub).as_posix() for f in stray[:10]))
    for f in pub.rglob("*.html"):
        rel = f.relative_to(pub).as_posix()
        if rel.startswith("downloads/"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if f"/{FILES}/" in text or re.search(r"<a[^>]*\sdownload[\s=>]", text):
            fail(f"a download link is in a view-level page: {rel}")
    for f in (pub / "_gate").rglob("*"):
        if f.is_file() and f.suffix.lower() not in GATE_PUBLIC_EXT:
            fail(f"unexpected file type in the public /_gate/ folder: {f.relative_to(pub).as_posix()}")
    bad = [f for f in pub.rglob("*") if f.is_file() and (f.name in (".env", "gate-config.js", ".gate-salt") or "_work" in f.parts)]
    if bad:
        fail("a private file is in public/: " + ", ".join(f.relative_to(pub).as_posix() for f in bad))
    text_ext = {".html", ".css", ".js", ".json", ".md", ".txt", ".vtt", ".svg", ".xml", ".webmanifest"}
    for f in pub.rglob("*"):
        if f.is_file() and f.suffix.lower() in text_ext:
            t = f.read_text(encoding="utf-8", errors="replace").lower()
            if any(c and c in t for c in codes):
                fail(f"an access code appears in a published file: {f.relative_to(pub).as_posix()} (the code itself is not printed)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, default=HERE / "hub.config.json", help="default: hub.config.json beside build.py")
    ap.add_argument("--root", type=Path, help="the brand-pack root (default: the folder above this one)")
    ap.add_argument("--out", type=Path, help="default: _deploy beside build.py")
    ap.add_argument("--no-zip", action="store_true", help="skip the zips")
    ap.add_argument("--new-salt", action="store_true", help="new salt (signs everyone out)")
    ap.add_argument("--dry-run", action="store_true", help="list what would be published; write nothing, need no codes")
    ns = ap.parse_args()

    if not ns.config.exists():
        fail(f"no config at {ns.config}: copy hub.config.example.json to hub.config.json and fill it in")
    try:
        cfg = json.loads(ns.config.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        fail(f"{ns.config} is not valid JSON: {e}")
    root = (ns.root or HERE.parent).resolve()
    out = (ns.out or HERE / "_deploy").resolve()
    if out.exists() and any(out.iterdir()) and not (out / "hub-manifest.json").exists() and not (out / "public").is_dir():
        fail(f"{out} exists and does not look like a hub build; refusing to delete it (choose another --out)")
    if out == root or out in root.parents:
        fail("--out cannot be the pack root or a folder above it")
    hub = Hub(cfg, root, HERE, out)
    plan = hub.discover()

    if ns.dry_run:
        print(f"pack root: {root}")
        for k, v in plan.items():
            if k == "film":
                print(f"  film:     {', '.join(v)}")
            elif k == "profile":
                print(f"  profile:  {', '.join(v)}{'' if fitz else '  (no PyMuPDF: no page reader)'}")
            elif k == "website":
                print(f"  website:  {v['pages']} pages, home shots for {', '.join(v['shots']) or 'none'}")
            elif k == "imagery":
                print(f"  imagery:  {len(v['renders'])} renders, {len(v['ai'])} AI images")
            elif k == "bumper":
                print(f"  bumper:   {', '.join(sorted(v))}")
            elif k == "brand":
                print(f"  brand:    {len(v['svg'])} SVG, {len(v['png'])} PNG, guide {'yes' if v.get('guide') else 'no'}")
            elif k == "docs":
                print(f"  docs:     {', '.join(v) or 'none'}")
        missing = [k for k in ("bumper", "film", "profile", "website", "brand", "imagery") if k not in plan]
        if missing:
            print(f"  not found (section left out): {', '.join(missing)}")
        env = {**read_env_file(HERE / ".env"), **os.environ}
        print(f"codes: HUB_VIEW_CODE {'set' if env.get('HUB_VIEW_CODE') else 'NOT SET'}, "
              f"HUB_DOWNLOAD_CODE {'set' if env.get('HUB_DOWNLOAD_CODE') else 'not set (downloads stay locked)'}")
        print("dry run: nothing written")
        return 0

    for k, v in read_env_file(HERE / ".env").items():
        os.environ.setdefault(k, v)
    view = norm_code(os.environ.get("HUB_VIEW_CODE", ""))
    download = norm_code(os.environ.get("HUB_DOWNLOAD_CODE", ""))
    if len(view) < MIN_CODE:
        fail(f"set HUB_VIEW_CODE (at least {MIN_CODE} characters; four random words work well) in the environment or in 09-hub/.env")
    if download and len(download) < MIN_CODE:
        fail(f"HUB_DOWNLOAD_CODE must have at least {MIN_CODE} characters")
    if download and download == view:
        fail("HUB_DOWNLOAD_CODE must differ from HUB_VIEW_CODE")
    iterations = int((cfg.get("gate") or {}).get("iterations") or DEFAULT_ITERATIONS)
    if not 5_000 <= iterations <= 100_000:
        fail("gate.iterations must be between 5000 and 100000 (Netlify gives an edge function 50 ms of CPU)")

    result = hub.build(plan, make_zips=not ns.no_zip)
    refuse = " / ".join(dict.fromkeys(hub.plain("refuse403", l) for l in hub.langs))
    write_gate(out, HERE, view, download, iterations, ns.new_salt, refuse)
    base = write_toml(out, HERE)
    guards(hub.pub, [view, download])

    files = [f for f in hub.pub.rglob("*") if f.is_file()]
    manifest = [{"path": "/" + f.relative_to(hub.pub).as_posix(), "bytes": f.stat().st_size,
                 "level": "public" if f.relative_to(hub.pub).as_posix().startswith("_gate/") else
                          "download" if f.relative_to(hub.pub).as_posix().startswith("downloads/") else "view"} for f in sorted(files)]
    (out / "hub-manifest.json").write_text(json.dumps({"built": date.today().isoformat(), "sections": result["sections"],
                                                        "downloads_enabled": result["dl_enabled"], "files": manifest}, indent=1), encoding="utf-8")
    total = sum(m["bytes"] for m in manifest)
    gated = sum(m["bytes"] for m in manifest if m["level"] == "download")
    print(f"built {out}")
    print(f"  {len(files)} files, {total / 1048576:.1f} MB ({gated / 1048576:.1f} MB behind the download code)")
    print(f"  sections: {', '.join(result['sections'])}")
    print(f"  downloads: {'enabled' if result['dl_enabled'] else 'locked for everyone (HUB_DOWNLOAD_CODE not set)'}")
    print(f"  netlify.toml: {base}")
    print("next: node tools/test_gate.mjs _deploy   (offline check of the gate with the same codes)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except BuildError as e:
        print(e.code if isinstance(e.code, str) else e, file=sys.stderr)
        sys.exit(2)
