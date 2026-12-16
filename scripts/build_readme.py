#!/usr/bin/env python3
import argparse
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from urllib.parse import urlencode, urlsplit

try:
    from .sync import CATEGORIES, MODEL, ROOT, read_local, write_if_changed
except ImportError:
    from sync import CATEGORIES, MODEL, ROOT, read_local, write_if_changed

PAGE_URL = "https://freebeat.ai/kling-4-5-ai-video-generator"
REPO = "https://github.com/freebeatfit/awesome-kling-4-5-prompts"
SISTER = "https://github.com/freebeatfit/awesome-kling-video-prompts"
README_LIMIT = 512_000
FAL_MODELS = "https://fal.ai/models/kling/v4.5-preview"
DRAFT_EXAMPLE = f"{FAL_MODELS}/draft-to-video/examples"
FAL_OPENAPI = "https://fal.ai/api/openapi/queue/openapi.json?endpoint_id=kling/v4.5-preview"
PUBLIC_LISTS = {
    "fal OpenAPI / Text": f"{FAL_OPENAPI}/text-to-video",
    "fal OpenAPI / Frames": f"{FAL_OPENAPI}/image-to-video",
    "fal OpenAPI / Draft": f"{FAL_OPENAPI}/draft-to-video",
    "Higgsfield launch guide": "https://higgsfield.ai/blog/kling-4-5-on-higgsfield",
    "Higgsfield model page": "https://higgsfield.ai/kling/4-5",
    "Kling AI launch · Dec 14, 2026": "https://kling.ai/blog/kling45preview-is-now-live-subscribers-get-early-access",
    "APIModels discovery index": "https://apimodels.app/kling-4-5-prompts",
    "WaytoAGI discovery index": "https://www.waytoagi.com/p/model-archive/en/kling45-preview/cases/",
}


@dataclass(frozen=True)
class Labels:
    language: str
    counts: str
    make: str
    intro: str
    sister: str
    comparison: str
    columns: tuple
    rows: tuple
    how_title: str
    how_steps: tuple
    contents: str
    categories: tuple
    prompt: str
    full_prompt: str
    try_it: str
    skill: str
    skill_text: str
    add: str
    issue: str
    pull_request: str
    star: str
    credits: str
    credit_text: str


LABELS = {
    'en': Labels(
        'English',
        '{prompts} prompts from {creators} creators, updated daily',
        'Make a Kling video now',
        ('**Up to 45 s** in one generation. **52,000-character English prompts.** Kling 4.5 Preview by '
         'Kuaishou turns text or start/end frames into multi-shot stories, anime action and long takes with '
         'native sound. Draft at **480p** and finish at **1080p**.'),
        f'> More Kling versions · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README vs. one-click on Freebeat',
        ('Copy from README', 'One-click on Freebeat'),
        (('Prompt', 'Copy and paste', 'Open the Kling generator'),
         ('Frames', 'Prepare the first and last images', 'Open Kling to work with your images'),
         ('Format', 'Choose duration and ratio', 'Set the format in the generator'),
         ('Music video', 'Plan the scene and sound', 'Start from a Kling music video prompt'),
         ('Draft', 'Compare cuts, motion and sound', 'Open the generator from any example')),
        'How Kling 4.5 prompts work',
        ('**Timed shots.** Write `[0-4s] Wide on the station` and `[4-9s] Cut to her hand on the clock`. For '
         'a long take, mark the beats and ask for one continuous shot.',
         '**Native sound.** Name each speaker or singer, quote the line or lyric, and place the music or '
         'sound effect where it should land.',
         '**Start/end frames.** Use `@image_1` for the start and `@image_2` for the end. Supply either or '
         'both. Text-to-video ratios are auto, 16:9, 9:16, 1:1, 4:3, 3:4 and 21:9. Image-to-video follows '
         'the start image, or the end image when supplied alone.',
         '**3–45 s.** Set an integer duration or use auto to read timing from the prompt. On fal, auto '
         'duration is `null`. The prompt budget is English characters / 52,000 + other characters / 22,000 ≤ 1.',
         '**480p → 1080p.** Check timing and sound in a 480p draft. Send the chosen `draft_id` to [fal Draft '
         'to Video]({DRAFT_EXAMPLE}) within **14 days**, from the same account.'),
        'Contents',
        ('Music Videos & Singing',
         'Action & Adventure',
         'Timed Multi-shot Stories',
         'Anime & Animation',
         'Product & Ads',
         'Dialogue Scenes',
         'Long Takes',
         'Start → End Frames',
         'More'),
        'Prompt',
        'Read the full prompt',
        'Try it on Freebeat',
        'Install as a skill',
        'Use these prompts in Claude Code or Codex.',
        'Add a prompt',
        'Submit an issue',
        'Open a pull request',
        'Star this repo to find it again.',
        'Credits',
        ('Prompts and previews belong to the creators linked on each entry. Thanks to the public lists and '
         'official guides that led us to their posts.'),
    ),
    'pt': Labels(
        'Português',
        '{prompts} prompts de {creators} criadores, com atualização diária',
        'Crie um vídeo com Kling agora',
        ('**Até 45 s** em uma geração. **52.000 caracteres em inglês por prompt.** O Kling 4.5 Preview da '
         'Kuaishou gera cenas com vários planos, ação em anime e planos-sequência, com som nativo, a partir '
         'de texto ou quadros inicial e final. Teste em **480p** e finalize em **1080p**.'),
        f'> Outras versões do Kling · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README ou um clique no Freebeat',
        ('Copiar do README', 'Um clique no Freebeat'),
        (('Prompt', 'Copie e cole', 'Abra o gerador Kling'),
         ('Quadros', 'Prepare as imagens inicial e final', 'Abra o Kling para usar suas imagens'),
         ('Formato', 'Escolha duração e proporção', 'Defina o formato no gerador'),
         ('Videoclipe', 'Planeje a cena e o som', 'Comece com um prompt musical'),
         ('Rascunho', 'Compare cortes, movimento e som', 'Abra o gerador em qualquer exemplo')),
        'Como funcionam os prompts do Kling 4.5',
        ('**Planos cronometrados.** Escreva `[0-4s]` para a abertura e `[4-9s]` para o próximo plano. Para '
         'um plano-sequência, marque as ações e peça uma tomada contínua.',
         '**Som nativo.** Indique quem fala ou canta, escreva as falas ou a letra e encaixe a música e os '
         'efeitos nos momentos desejados.',
         '**Quadros.** Use `@image_1` no início e `@image_2` no fim. Use um ou ambos. Texto para vídeo '
         'aceita auto, 16:9, 9:16, 1:1, 4:3, 3:4 e 21:9. Imagem para vídeo segue a imagem inicial, ou a '
         'final quando usada sozinha.',
         '**3–45 s.** Escolha segundos inteiros ou use auto (`null` no fal) para ler a duração do prompt. '
         'Limite: caracteres em inglês / 52.000 + outros / 22.000 ≤ 1.',
         '**480p → 1080p.** Confira os cortes e o som no rascunho. Envie o `draft_id` ao [fal Draft to '
         'Video]({DRAFT_EXAMPLE}) em até **14 dias**, pela mesma conta.'),
        'Índice',
        ('Videoclipes e canto',
         'Ação e aventura',
         'Histórias com planos cronometrados',
         'Anime e animação',
         'Produtos e anúncios',
         'Cenas com diálogo',
         'Planos-sequência',
         'Quadro inicial → final',
         'Mais'),
        'Prompt',
        'Leia o prompt completo',
        'Experimente no Freebeat',
        'Instale como skill',
        'Use estes prompts no Claude Code ou no Codex.',
        'Adicione um prompt',
        'Abra uma issue',
        'Abra um pull request',
        'Dê uma estrela ao repositório para encontrá-lo de novo.',
        'Créditos',
        ('Os prompts e as prévias pertencem aos criadores citados em cada item. Agradecemos às listas '
         'públicas e guias oficiais que nos levaram às postagens.'),
    ),
    'es': Labels(
        'Español',
        '{prompts} prompts de {creators} creadores, con actualizaciones diarias',
        'Crea un vídeo con Kling ahora',
        ('**Hasta 45 s** por generación. **52.000 caracteres en inglés por prompt.** Kling 4.5 Preview de '
         'Kuaishou convierte texto o fotogramas iniciales y finales en historias de varios planos, acción '
         'anime y planos secuencia con sonido nativo. Prueba a **480p** y termina en **1080p**.'),
        f'> Otras versiones de Kling · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README o un clic en Freebeat',
        ('Copiar del README', 'Un clic en Freebeat'),
        (('Prompt', 'Copia y pega', 'Abre el generador Kling'),
         ('Fotogramas', 'Prepara la primera y última imagen', 'Abre Kling para usar tus imágenes'),
         ('Formato', 'Elige duración y proporción', 'Configura el formato en el generador'),
         ('Videoclip', 'Planifica la escena y el sonido', 'Empieza con un prompt musical'),
         ('Borrador', 'Compara cortes, movimiento y sonido', 'Abre el generador desde cualquier ejemplo')),
        'Cómo funcionan los prompts de Kling 4.5',
        ('**Planos con tiempo.** Escribe `[0-4s]` para la apertura y `[4-9s]` para el siguiente plano. Para '
         'un plano secuencia, marca los momentos y pide una toma continua.',
         '**Sonido nativo.** Indica quién habla o canta, escribe la frase o la letra y sitúa la música y los '
         'efectos donde deben sonar.',
         '**Fotogramas.** Usa `@image_1` al inicio y `@image_2` al final. Usa uno o ambos. Texto a vídeo '
         'admite auto, 16:9, 9:16, 1:1, 4:3, 3:4 y 21:9. Imagen a vídeo conserva el formato de la imagen '
         'inicial o de la final si es la única.',
         '**3–45 s.** Elige segundos enteros o usa auto (`null` en fal) para leer la duración del prompt. '
         'Límite: caracteres en inglés / 52.000 + otros / 22.000 ≤ 1.',
         '**480p → 1080p.** Revisa cortes y sonido en el borrador. Envía el `draft_id` a [fal Draft to '
         'Video]({DRAFT_EXAMPLE}) en **14 días**, desde la misma cuenta.'),
        'Índice',
        ('Videoclips y canto',
         'Acción y aventura',
         'Historias con planos cronometrados',
         'Anime y animación',
         'Productos y anuncios',
         'Escenas con diálogo',
         'Planos secuencia',
         'Fotograma inicial → final',
         'Más'),
        'Prompt',
        'Lee el prompt completo',
        'Pruébalo en Freebeat',
        'Instala la skill',
        'Usa estos prompts en Claude Code o Codex.',
        'Añade un prompt',
        'Abre una issue',
        'Abre un pull request',
        'Dale una estrella al repositorio para volver a encontrarlo.',
        'Créditos',
        ('Los prompts y las vistas previas pertenecen a los creadores enlazados en cada entrada. Gracias a '
         'las listas públicas y guías oficiales.'),
    ),
    'ja': Labels(
        '日本語',
        '{creators} 人のクリエイターによる {prompts} 件のプロンプトを毎日更新',
        '今すぐ Kling 動画を作る',
        ('**1 回の生成で最大 45 秒。英語プロンプトは 52,000 文字まで。** 快手の Kling 4.5 Preview '
         'は、テキストや開始・終了フレームから、音声付きのマルチショット、アニメアクション、長回しを生成します。**480p** で試し、**1080p** で仕上げます。'),
        f'> ほかの Kling バージョン · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README からコピー / Freebeat でワンクリック',
        ('README からコピー', 'Freebeat でワンクリック'),
        (('プロンプト', 'コピーして貼り付け', 'Kling ジェネレーターを開く'),
         ('フレーム', '最初と最後の画像を用意', 'Kling で画像を使う'),
         ('形式', '秒数と画面比率を選択', 'ジェネレーターで形式を設定'),
         ('MV', '演出と音を決める', '音楽用プロンプトから始める'),
         ('下書き', 'カット、動き、音を比較', '各作例からジェネレーターを開く')),
        'Kling 4.5 プロンプトの書き方',
        ('**ショットごとの秒数。** 冒頭を `[0-4s]`、次のカットを `[4-9s]` と書きます。長回しでは動作ごとの時間を示し、ワンカットと指定します。',
         '**ネイティブ音声。** 話す人や歌う人を決め、台詞や歌詞を引用し、音楽や効果音が入るタイミングを書きます。',
         '**開始・終了フレーム。** `@image_1` が開始、`@image_2` が終了です。片方でも両方でも使えます。テキストから動画は '
         'auto、16:9、9:16、1:1、4:3、3:4、21:9。画像から動画は開始画像の比率に従い、終了画像だけならその比率を使います。',
         '**3〜45 秒。** 秒数を整数で指定するか、auto（fal では `null`）でプロンプトの時間を読み取ります。英語文字数 / 52,000 + その他の文字数 / 22,000 ≤ 1。',
         '**480p → 1080p。** 下書きでカットと音を確認し、同じアカウントで **14 日以内**に `draft_id` を [fal Draft to '
         'Video]({DRAFT_EXAMPLE}) に渡します。'),
        '目次',
        ('ミュージックビデオと歌唱',
         'アクションと冒険',
         'タイムコード付きストーリー',
         'アニメーション',
         '商品と広告',
         '会話シーン',
         '長回し',
         '開始 → 終了フレーム',
         'その他'),
        'プロンプト',
        'プロンプト全文を見る',
        'Freebeat で試す',
        'スキルとしてインストール',
        'Claude Code や Codex でプロンプトを活用できます。',
        'プロンプトを追加',
        'Issue を作成',
        'プルリクエストを作成',
        'また見つけられるように、このリポジトリにスターを付けてください。',
        'クレジット',
        'プロンプトとプレビューは各項目に記載したクリエイターのものです。公開リストと公式ガイドに感謝します。',
    ),
    'ko': Labels(
        '한국어',
        '크리에이터 {creators}명의 프롬프트 {prompts}개, 매일 업데이트',
        '지금 Kling 영상 만들기',
        ('**한 번에 최대 45초. 영어 프롬프트 52,000자.** 콰이쇼우의 Kling 4.5 Preview는 텍스트나 시작·끝 프레임을 네이티브 오디오가 있는 멀티숏, 애니메이션 '
         '액션, 롱테이크로 만듭니다. **480p**로 시험하고 **1080p**로 마무리하세요.'),
        f'> 다른 Kling 버전 · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README에서 복사 또는 Freebeat에서 한 번에 열기',
        ('README에서 복사', 'Freebeat에서 원클릭'),
        (('프롬프트', '복사해서 붙여넣기', 'Kling 생성기 열기'),
         ('프레임', '시작과 끝 이미지 준비', 'Kling에서 이미지 사용'),
         ('형식', '길이와 비율 선택', '생성기에서 형식 설정'),
         ('뮤직비디오', '장면과 사운드 구성', '음악용 프롬프트로 시작'),
         ('초안', '컷, 움직임, 사운드 비교', '각 예제에서 생성기 열기')),
        'Kling 4.5 프롬프트 작성법',
        ('**숏의 시간.** 첫 숏은 `[0-4s]`, 다음 숏은 `[4-9s]`처럼 적으세요. 롱테이크는 동작마다 시간을 주고 한 번에 이어 달라고 요청하세요.',
         '**네이티브 오디오.** 말하거나 노래할 사람을 정하고 대사와 가사를 인용한 뒤 음악과 효과음의 타이밍을 적으세요.',
         '**시작·끝 프레임.** `@image_1`은 시작, `@image_2`는 끝입니다. 하나 또는 둘 다 사용하세요. 텍스트 영상 비율은 auto, 16:9, 9:16, 1:1, '
         '4:3, 3:4, 21:9입니다. 이미지 영상은 시작 이미지의 비율을 따르며, 끝 이미지만 있으면 그 비율을 사용합니다.',
         '**3–45초.** 정수로 지정하거나 auto(fal의 `null`)로 프롬프트에서 길이를 읽으세요. 영어 글자 수 / 52,000 + 기타 글자 수 / 22,000 ≤ 1.',
         '**480p → 1080p.** 초안으로 컷과 소리를 확인하고 같은 계정의 `draft_id`를 **14일 이내** [fal Draft to '
         'Video]({DRAFT_EXAMPLE})로 보내세요.'),
        '목차',
        ('뮤직비디오와 노래', '액션과 모험', '시간을 지정한 멀티숏 이야기', '애니메이션', '제품과 광고', '대화 장면', '롱테이크', '시작 → 끝 프레임', '기타'),
        '프롬프트',
        '전체 프롬프트 보기',
        'Freebeat에서 사용해 보기',
        '스킬 설치',
        'Claude Code나 Codex에서 이 프롬프트를 사용하세요.',
        '프롬프트 추가',
        '이슈 등록',
        '풀 리퀘스트 열기',
        '다시 찾을 수 있도록 저장소에 별을 남겨 주세요.',
        '크레딧',
        '프롬프트와 미리보기는 각 항목에 링크된 크리에이터의 것입니다. 원본 게시물을 찾게 해 준 공개 목록과 공식 가이드에 감사드립니다.',
    ),
    'de': Labels(
        'Deutsch',
        '{prompts} Prompts von {creators} Kreativen, täglich aktualisiert',
        'Jetzt ein Kling-Video erstellen',
        ('**Bis zu 45 s** pro Generierung. **52.000 englische Zeichen pro Prompt.** Kling 4.5 Preview von '
         'Kuaishou macht aus Text oder Start- und Endbildern Szenen mit mehreren Einstellungen, Anime-Action '
         'und lange Takes mit nativem Ton. Entwurf in **480p**, Finale in **1080p**.'),
        f'> Weitere Kling-Versionen · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README oder ein Klick auf Freebeat',
        ('Aus README kopieren', 'Ein Klick in Freebeat'),
        (('Prompt', 'Kopieren und einfügen', 'Kling-Generator öffnen'),
         ('Bilder', 'Start- und Endbild vorbereiten', 'Bilder in Kling verwenden'),
         ('Format', 'Dauer und Seitenverhältnis wählen', 'Format im Generator einstellen'),
         ('Musikvideo', 'Szene und Ton planen', 'Mit einem Musikvideo-Prompt starten'),
         ('Entwurf', 'Schnitte, Bewegung und Ton vergleichen', 'Generator aus jedem Beispiel öffnen')),
        'So funktionieren Kling-4.5-Prompts',
        ('**Einstellungen mit Zeitangaben.** Schreibe `[0-4s]` für die erste und `[4-9s]` für die nächste '
         'Einstellung. Bei einem langen Take markierst du die Aktionen und verlangst eine durchgehende '
         'Einstellung.',
         '**Nativer Ton.** Lege Sprecher oder Sänger fest, zitiere Dialog oder Liedtext und platziere Musik '
         'und Effekte zeitlich.',
         '**Start- und Endbild.** `@image_1` ist der Anfang, `@image_2` das Ende. Nutze eines oder beide. '
         'Text zu Video unterstützt auto, 16:9, 9:16, 1:1, 4:3, 3:4 und 21:9. Bild zu Video übernimmt das '
         'Format des Startbilds oder, falls nur dieses vorliegt, des Endbilds.',
         '**3–45 s.** Wähle ganze Sekunden oder lasse auto (`null` bei fal) die Dauer aus dem Prompt lesen. '
         'Englische Zeichen / 52.000 + andere Zeichen / 22.000 ≤ 1.',
         '**480p → 1080p.** Prüfe Schnitt und Ton im Entwurf. Sende die `draft_id` innerhalb von **14 '
         'Tagen** aus demselben Konto an [fal Draft to Video]({DRAFT_EXAMPLE}).'),
        'Inhalt',
        ('Musikvideos und Gesang',
         'Action und Abenteuer',
         'Geschichten mit getakteten Einstellungen',
         'Anime und Animation',
         'Produkte und Werbung',
         'Dialogszenen',
         'Lange Takes',
         'Start- → Endbild',
         'Weitere'),
        'Prompt',
        'Ganzen Prompt lesen',
        'In Freebeat ausprobieren',
        'Als Skill installieren',
        'Nutze diese Prompts in Claude Code oder Codex.',
        'Prompt hinzufügen',
        'Issue erstellen',
        'Pull Request öffnen',
        'Gib dem Repository einen Stern, damit du es wiederfindest.',
        'Danksagung',
        ('Prompts und Vorschaubilder gehören den verlinkten Kreativen. Danke an die öffentlichen Listen und '
         'offiziellen Guides.'),
    ),
    'fr': Labels(
        'Français',
        '{prompts} prompts de {creators} créateurs, avec une mise à jour quotidienne',
        'Créez une vidéo maintenant',
        ('**Jusqu’à 45 s** par génération. **52 000 caractères en anglais par prompt.** Kling 4.5 Preview de '
         'Kuaishou transforme du texte ou des images de début et de fin en récits à plusieurs plans, action '
         'anime et plans-séquences avec son natif. Brouillon en **480p**, rendu final en **1080p**.'),
        f'> Autres versions de Kling · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README ou un clic sur Freebeat',
        ('Copiez un prompt', 'Ouvrez-le dans Freebeat'),
        (('Prompt', 'Copier et coller', 'Ouvrir le générateur Kling'),
         ('Images', 'Préparer la première et la dernière image', 'Utiliser ses images dans Kling'),
         ('Format', 'Choisir la durée et le ratio', 'Régler le format dans le générateur'),
         ('Clip musical', 'Préparer la scène et le son', 'Partir d’un prompt musical'),
         ('Brouillon',
          'Comparer les coupes, le mouvement et le son',
          'Ouvrir le générateur depuis un exemple')),
        'Comment rédiger un prompt Kling 4.5',
        ('**Plans minutés.** Écrivez `[0-4s]` pour l’ouverture et `[4-9s]` pour le plan suivant. Pour un '
         'plan-séquence, décrivez les actions au fil d’une seule prise.',
         '**Son natif.** Indiquez qui parle ou chante, citez les paroles et précisez quand la musique et les '
         'effets doivent entrer.',
         '**Images de début et de fin.** Utilisez `@image_1` au début et `@image_2` à la fin. Utilisez une '
         'image ou les deux. Texte vers vidéo accepte auto, 16:9, 9:16, 1:1, 4:3, 3:4 et 21:9. Image vers '
         'vidéo reprend le ratio de la première image fournie.',
         '**3–45 s.** Choisissez un nombre entier de secondes ou laissez auto (`null` chez fal) lire la '
         'durée du prompt. Caractères anglais / 52 000 + autres / 22 000 ≤ 1.',
         '**480p → 1080p.** Vérifiez le montage et le son en brouillon. Envoyez le `draft_id` à [fal Draft '
         'to Video]({DRAFT_EXAMPLE}) dans les **14 jours**, sur le même compte.'),
        'Sommaire',
        ('Clips musicaux et chant',
         'Action et aventure',
         'Récits en plans minutés',
         'Anime et animation',
         'Produits et publicités',
         'Scènes dialoguées',
         'Plans-séquences',
         'Image de début → de fin',
         'Autres'),
        'Prompt',
        'Lire le prompt complet',
        'Essayer sur Freebeat',
        'Installer comme skill',
        'Utilisez ces prompts dans Claude Code ou Codex.',
        'Ajouter un prompt',
        'Ouvrir une issue',
        'Ouvrir une pull request',
        'Ajoutez une étoile au dépôt pour le retrouver.',
        'Crédits',
        ('Les prompts et aperçus appartiennent aux créateurs cités. Merci aux galeries et listes publiques '
         'qui nous ont menés à leurs publications.'),
    ),
    'hi': Labels(
        'हिन्दी',
        '{creators} क्रिएटर्स के {prompts} प्रॉम्प्ट्स, रोज़ाना अपडेट',
        'अभी Kling वीडियो बनाएं',
        ('**एक बार में 45 सेकंड तक। अंग्रेज़ी प्रॉम्प्ट में 52,000 अक्षर।** Kuaishou का Kling 4.5 Preview '
         'टेक्स्ट या शुरुआती और आखिरी फ़्रेम से कई शॉट वाली कहानी, ऐनिमे एक्शन और लंबे टेक बनाता है। आवाज़ '
         'साथ में बनती है। **480p** में ड्राफ़्ट देखें और **1080p** में पूरा करें।'),
        f'> Kling के दूसरे संस्करण · **[Awesome Kling Video Prompts →]({SISTER})**',
        'README या Freebeat पर एक क्लिक',
        ('README से कॉपी करें', 'Freebeat पर वन-क्लिक'),
        (('प्रॉम्प्ट', 'कॉपी और पेस्ट करें', 'Kling जनरेटर खोलें'),
         ('फ़्रेम', 'पहली और आखिरी तस्वीर तैयार करें', 'Kling में तस्वीरें इस्तेमाल करें'),
         ('फ़ॉर्मैट', 'अवधि और अनुपात चुनें', 'जनरेटर में फ़ॉर्मैट सेट करें'),
         ('म्यूज़िक वीडियो', 'दृश्य और आवाज़ तय करें', 'म्यूज़िक वीडियो प्रॉम्प्ट से शुरू करें'),
         ('ड्राफ़्ट', 'कट, गति और आवाज़ देखें', 'किसी भी उदाहरण से जनरेटर खोलें')),
        'Kling 4.5 प्रॉम्प्ट कैसे लिखें',
        ('**शॉट का समय।** पहले शॉट के लिए `[0-4s]` और अगले के लिए `[4-9s]` लिखें। लंबे टेक में हर क्रिया का '
         'समय दें और एक ही लगातार शॉट माँगें।',
         '**साथ में बनने वाली आवाज़।** बताएं कौन बोलेगा या गाएगा, पंक्ति लिखें और संगीत या ध्वनि प्रभाव का '
         'समय दें।',
         '**शुरुआती और आखिरी फ़्रेम।** शुरुआत के लिए `@image_1` और अंत के लिए `@image_2` लिखें। एक या दोनों '
         'तस्वीरें दें। टेक्स्ट से वीडियो में auto, 16:9, 9:16, 1:1, 4:3, 3:4 और 21:9 हैं। तस्वीर से वीडियो '
         'में शुरुआती तस्वीर का अनुपात आता है, या सिर्फ़ आखिरी तस्वीर देने पर उसका अनुपात।',
         '**3–45 सेकंड।** पूरे सेकंड चुनें या प्रॉम्प्ट से अवधि पढ़ने के लिए auto (fal में `null`) रखें। '
         'अंग्रेज़ी अक्षर / 52,000 + दूसरे अक्षर / 22,000 ≤ 1।',
         '**480p → 1080p।** ड्राफ़्ट में कट और आवाज़ देखें। उसी खाते से **14 दिनों** में `draft_id` [fal '
         'Draft to Video]({DRAFT_EXAMPLE}) को दें।'),
        'विषय-सूची',
        ('म्यूज़िक वीडियो और गायन',
         'एक्शन और रोमांच',
         'समयबद्ध शॉट वाली कहानियाँ',
         'ऐनिमे और ऐनिमेशन',
         'उत्पाद और विज्ञापन',
         'संवाद वाले दृश्य',
         'लंबे टेक',
         'शुरुआती → आखिरी फ़्रेम',
         'और'),
        'प्रॉम्प्ट',
        'पूरा प्रॉम्प्ट पढ़ें',
        'Freebeat पर आज़माएं',
        'स्किल के रूप में इंस्टॉल करें',
        'Claude Code या Codex में इन प्रॉम्प्ट्स का उपयोग करें।',
        'प्रॉम्प्ट जोड़ें',
        'Issue सबमिट करें',
        'Pull Request खोलें',
        'इसे दोबारा आसानी से खोजने के लिए रिपॉजिटरी को Star करें।',
        'श्रेय',
        ('प्रॉम्प्ट्स और प्रीव्यू हर एंट्री से जुड़े क्रिएटर्स के हैं। मूल पोस्ट तक पहुंचाने वाली पब्लिक '
         'लिस्ट्स और ऑफिशियल गाइड्स का धन्यवाद।'),
    ),
    'zh-CN': Labels(
        '简体中文',
        '收录 {creators} 位创作者的 {prompts} 条提示词，每日更新',
        '立即用可灵 Kling 做视频',
        ('**单次最长 45 秒，英文提示词最多 52,000 字符。** 快手可灵 Kling 4.5 Preview 用文字或首尾帧生成带原生声音的多镜头剧情、动漫动作和长镜头。**480p** '
         '先看草稿，**1080p** 再出成片。'),
        f'> 可灵其他视频版本 · **[Awesome Kling Video Prompts →]({SISTER})**',
        '从 README 复制，或在 Freebeat 一键打开',
        ('复制 README 提示词', '在 Freebeat 一键打开'),
        (('提示词', '复制后粘贴', '打开可灵生成器'),
         ('首尾帧', '准备第一帧和最后一帧', '在可灵里使用图片'),
         ('视频规格', '选择时长和画面比例', '在生成器里设置规格'),
         ('音乐视频', '构思场景与声音', '从音乐视频提示词开始'),
         ('草稿', '比较剪辑、动作和声音', '从任意示例打开生成器')),
        'Kling 4.5 提示词怎么写',
        ('**给镜头标时间。** 用 `[0-4s]` 写开场，`[4-9s]` 写下一个镜头。长镜头也可以给动作分段，并明确全程一镜到底。',
         '**声音写进提示词。** 写清谁说、谁唱，给出对白或歌词，并标明音乐和音效在何时响起。',
         '**首尾帧。** 用 `@image_1` 指首帧，`@image_2` 指尾帧。可只给一张，也可同时给两张。文生视频支持 '
         'auto、16:9、9:16、1:1、4:3、3:4、21:9。图生视频跟随首图比例，只给尾图时跟随尾图。',
         '**3–45 秒。** 选整数秒数，或用 auto 让模型读提示词里的时长，fal 的字段值为 `null`。英文字符数 / 52,000 + 其他字符数 / 22,000 ≤ 1。',
         '**480p → 1080p。** 先在草稿里核对切点和声音，再用同一账户在 **14 天内**把 `draft_id` 交给 [fal Draft to '
         'Video]({DRAFT_EXAMPLE})。'),
        '目录',
        ('音乐视频与演唱', '动作与冒险', '带时间轴的多镜头剧情', '动漫与动画', '产品与广告', '对白场景', '长镜头', '首帧 → 尾帧', '更多'),
        '提示词',
        '阅读完整提示词',
        '在 Freebeat 试做',
        '安装为技能',
        '在 Claude Code 或 Codex 中使用这些提示词。',
        '提交提示词',
        '提交 Issue',
        '发起 Pull Request',
        '给仓库点个 Star，下次直接找到。',
        '鸣谢',
        '提示词和预览图归每条所链接的创作者所有。感谢公开列表与官方指南帮我们找到原帖。',
    ),
}


def freebeat_url(prompt_id=None):
    query = {"prompt_id": prompt_id} if prompt_id else {}
    query.update(utm_source="github", utm_medium="awesome", utm_campaign="kling-4-5")
    return f"{PAGE_URL}?{urlencode(query)}"


def readme_path(language):
    return Path("README.md" if language == "en" else f"README.{language}.md")


def code_block(prompt):
    longest = max((len(run) for run in re.findall(r"`+", prompt)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}text\n{prompt}\n{fence}"


def has_preview(entry, root=ROOT):
    return bool(entry.get("has_preview", True)) and (root / "previews" / f"{entry['id']}.jpg").is_file()


def image_link(entry, width, prefix=""):
    url = escape(freebeat_url(entry["id"]), quote=True)
    title = escape(entry["title"], quote=True)
    path = f"{prefix}previews/{entry['id']}.jpg"
    return f'<a href="{url}"><img src="{path}" width="{width}" alt="{title}" title="{title}"></a>'


def hero(grouped):
    music, *other_groups = grouped.values()
    picks = [e for e in music if has_preview(e)][:3]
    for group in other_groups:
        item = next((e for e in group if has_preview(e)), None)
        if item:
            picks.append(item)
    picked = {entry["id"] for entry in picks}
    extras = sorted(
        (entry for group in grouped.values() for entry in group if entry["id"] not in picked and has_preview(entry)),
        key=rank,
    )
    return (picks + extras)[:9]


def rank(entry):
    return -entry.get("likes", 0), entry["id"]


def render_entry(entry, labels, compact, prefix=""):
    entry_id = entry["id"]
    text = entry["prompt"]
    creator = entry["creator"]
    post_url = entry["post_url"]
    if post_url:
        if urlsplit(post_url).hostname in {"x.com", "twitter.com"}:
            creator = f"@{creator}"
        creator = f"[{creator}]({post_url})"
    lines = [
        f'<a id="{entry_id}"></a>',
        f"### {escape(entry['title'])}",
        "",
    ]
    if has_preview(entry):
        lines += [image_link(entry, 260, prefix), ""]
    lines += [
        f"`{MODEL}` · {creator} · **[{labels.try_it} →]({freebeat_url(entry_id)})**",
        "",
        "<details>",
        f"<summary>{labels.prompt}</summary>",
        "",
        code_block("\n".join(text.splitlines()[:3])[:250] + "…" if compact else text),
        "",
    ]
    if compact:
        lines += [f"[{labels.full_prompt}](prompts/{entry['category']}.md#{entry_id})", ""]
    lines += ["</details>", ""]
    return "\n".join(lines)


def render_readme(language, grouped, compact):
    labels = LABELS[language]
    entries = [entry for group in grouped.values() for entry in group]
    names = dict(zip(CATEGORIES, labels.categories, strict=True))
    language_row = " | ".join(
        f"**{other.language}**" if code == language else f"[{other.language}]({readme_path(code)})"
        for code, other in LABELS.items()
    )
    counts = labels.counts.format(prompts=len(entries), creators=len({e["creator"].lower() for e in entries}))
    lines = [language_row, "", "# Awesome Kling 4.5 Prompts", "", labels.sister, ""]
    images = hero(grouped)
    for start in range(0, len(images), 3):
        cells = " ".join(image_link(entry, 240) for entry in images[start:start + 3])
        lines.append(f'<p align="center">{cells}</p>')
    lines += [
        "", f"**{counts}**", "",
        f"**[▶ {labels.make} →]({freebeat_url()})**", "",
        labels.intro, "",
        f"## {labels.comparison}", "",
        f"|  | {labels.columns[0]} | {labels.columns[1]} |",
        "| --- | --- | --- |",
    ]
    lines.extend(f"| **{aspect}** | {copy} | {click} |" for aspect, copy, click in labels.rows)
    lines += ["", '<a id="how-kling-4-5-prompts-work"></a>', f"## {labels.how_title}", ""]
    lines.extend(f"{number}. {step.format(DRAFT_EXAMPLE=DRAFT_EXAMPLE)}" for number, step in enumerate(labels.how_steps, 1))
    lines += ["", f"## {labels.contents}", "", f"- [{labels.how_title}](#how-kling-4-5-prompts-work)"]
    lines.extend(f"- [{names[key]}](#{key}) ({len(group)})" for key, group in grouped.items() if group)
    lines += [f"- [{labels.skill}](#install-as-a-skill)", f"- [{labels.add}](#add-a-prompt)", ""]
    for key, group in grouped.items():
        if group:
            lines += [f'<a id="{key}"></a>', f"## {names[key]}", ""]
            lines.extend(render_entry(entry, labels, compact) for entry in group)
    sources = " · ".join(f"[{name}]({url})" for name, url in PUBLIC_LISTS.items())
    lines += [
        '<a id="install-as-a-skill"></a>', f"## {labels.skill}", "",
        f"{labels.skill_text} [SKILL.md](SKILL.md)", "",
        '<a id="add-a-prompt"></a>', f"## {labels.add}", "",
        f"[{labels.issue}]({REPO}/issues/new?template=add-a-prompt.yml) · "
        f"[{labels.pull_request}]({REPO}/compare)", "",
        f"★ **{labels.star}**", "", f"## {labels.credits}", "",
        labels.credit_text + " " + sources, "", "[MIT](LICENSE)", "",
    ]
    return "\n".join(lines)


def render_category_pages(grouped):
    pages = {}
    for category, title in zip(CATEGORIES, LABELS["en"].categories, strict=True):
        if grouped[category]:
            body = "\n".join(render_entry(entry, LABELS["en"], False, "../") for entry in grouped[category])
            pages[Path("prompts") / f"{category}.md"] = f"# {title}\n\n[Back to the gallery](../README.md#{category})\n\n{body}"
    return pages


def render_all(entries):
    grouped = {category: [] for category in CATEGORIES}
    for entry in sorted(entries, key=rank):
        grouped[entry["category"]].append(entry)
    pages = {readme_path(lang): render_readme(lang, grouped, compact=False) for lang in LABELS}
    if any(len(page.encode("utf-8")) >= README_LIMIT for page in pages.values()):
        pages = {readme_path(lang): render_readme(lang, grouped, compact=True) for lang in LABELS}
        if any(len(page.encode("utf-8")) >= README_LIMIT for page in pages.values()):
            raise ValueError("README exceeds the 512 KB limit even with prompt excerpts")
    pages.update(render_category_pages(grouped))
    return pages


def main():
    parser = argparse.ArgumentParser(description="Generate the localized Kling 4.5 galleries.")
    parser.add_argument("--check", action="store_true", help="Fail if generated Markdown is stale.")
    args = parser.parse_args()
    entries = read_local(ROOT / "data/prompts.json", None)
    if entries is None:
        parser.error("data/prompts.json is missing; run scripts/sync.py first")
    stale = []
    for name, page in render_all(entries).items():
        path = ROOT / name
        expected = page.encode("utf-8")
        if args.check:
            if not path.exists() or path.read_bytes() != expected:
                stale.append(str(name))
        else:
            write_if_changed(path, expected)
    if stale:
        print("Stale files: " + ", ".join(stale))
        return 1
    print("README and category pages are current." if args.check else "Generated README and category pages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
