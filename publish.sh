#!/data/data/com.termux/files/usr/bin/bash
# सामग्रीका नयाँ .bin GitHub (JTKData) मा चढाउने। Termux मा चलाउने।
# क्रम: ① vault_src/<प्याक>/ मा सादा JSON सच्याउने  ② Admin → 🔐 Vault → 📁 फोल्डर एकैचोटि
#       (स्रोत = vault_src, नतिजा = Downloads/jtk_bin)  ③ यो स्क्रिप्ट चलाउने।
# प्रयोग:  bash publish.sh [प्याक ...]            (खाली = नतिजा-फोल्डरमा भएका सबै प्याक)
#          उदाहरण: bash publish.sh phala   |   bash publish.sh phala swapna
# नतिजा-फोल्डर: JTK_BIN (पूर्वनिर्धारित ~/storage/downloads/jtk_bin); रेपो: JTKDATA_REPO (पूर्वनिर्धारित ~/JTKData)
# सुरक्षा: केवल .bin जान्छ। सादा .json कहिल्यै जाँदैन। नतिजामा नभएका प्याक छोइँदैन।
set -e
SRC="${JTK_BIN:-$HOME/storage/downloads/jtk_bin}"
REPO="${JTKDATA_REPO:-$HOME/JTKData}"
SKIP="ephe"   # ephe सादा बाइनरी हो — यो स्क्रिप्टले छोइँदैन

if [ "$#" -gt 0 ]; then PACKS="$*"; else
  PACKS=$(cd "$SRC" && for d in */; do d="${d%/}"; [ -n "$(find "$d" -name '*.bin' | head -1)" ] && echo "$d"; done)
fi
[ -n "$PACKS" ] || { echo "❌ $SRC भित्र कुनै <प्याक>/…bin भेटिएन। Vault ले बनाएको नतिजा-फोल्डर दिनुहोस्।"; exit 1; }

cd "$REPO"
if git ls-remote --exit-code origin >/dev/null 2>&1 && git rev-parse HEAD >/dev/null 2>&1; then
  git pull --rebase --autostash
fi
for p in $PACKS; do
  case " $SKIP " in *" $p "*) echo "⏭️ $p छोडियो"; continue;; esac
  if [ -z "$(find "$SRC/$p" -name '*.bin' 2>/dev/null | head -1)" ]; then echo "⚠️ $p: .bin छैन — छोडियो"; continue; fi
  mkdir -p "$p"
  find "$p" -type f ! -name manifest.json -delete 2>/dev/null || true
  (cd "$SRC/$p" && find . -type f -name '*.bin' -print0 | xargs -0 -I{} cp --parents {} "$REPO/$p/")
  echo "📦 $p: $(find "$p" -name '*.bin' | wc -l) फायल"
done
git add -A
if git diff --cached --quiet; then echo "कुनै परिवर्तन छैन।"; exit 0; fi
git commit -q -m "सामग्री अपडेट: $PACKS"
git push -u origin HEAD
echo "✅ पठाइयो। १–२ मिनेटमा Action ले index मिलाउँछ → Admin → 🔄 GitHub मा पुष्टि गर्नुहोस्।"
