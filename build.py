"""Build the Vercel site from the app built in ph1 (out.html).
Adds the Supabase client, public config and the adapter before the app script."""
import sys, re
src = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/ph1/out.html'
s = open(src, encoding='utf-8').read()
inject = ('<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/dist/umd/supabase.js"></script>\n'
          '<script src="/config.js"></script>\n<script src="/shim.js"></script>\n')
assert s.count('<script>') == 1
s = s.replace('<script>', inject + '<script>', 1)
s = re.sub(r'<meta name="claude:[^"]+" content="[^"]*">\n?', '', s)
# first </head> is the page's own; later ones live inside print templates in the app script
i = s.rfind('</body>')
# the app keeps <style> blocks inside <body>; load ours after them so it wins ties
s = s[:i] + '<link rel="stylesheet" href="/ui.css">\n<link rel="stylesheet" href="/ui2.css">\n<script src="/ui.js"></script>\n<script src="/ui2.js"></script>\n' + s[i:]
# installable app: manifest, icons and theme colour in the page head
s = s.replace('</head>', '<link rel="manifest" href="/manifest.webmanifest">\n<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">\n<meta name="theme-color" content="#1F412F">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="PH Field">\n</head>', 1)
open('index.html', 'w', encoding='utf-8').write(s)
print('index.html', len(s))
