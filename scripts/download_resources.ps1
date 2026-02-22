# Creates resources/ and downloads librispeech-lexicon.txt (OpenSLR SLR11)
New-Item -ItemType Directory -Force -Path "resources" | Out-Null

$dst = "resources/librispeech-lexicon.txt"

# You can change this URL to any trusted mirror/host you prefer.
# The OpenSLR SLR11 page is the canonical source. :contentReference[oaicite:4]{index=4}
$url = "https://www.openslr.org/resources/11/librispeech-lexicon.txt"

Invoke-WebRequest -Uri $url -OutFile $dst
Write-Host "Downloaded -> $dst"