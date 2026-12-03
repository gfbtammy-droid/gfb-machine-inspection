# Malay voice for the BM video lessons

The Malay voice was made in Descript (AI speech, project "VIDEO 1: Log masuk dan kenali aplikasi" in Tammy Ng's Drive),
one line per screen, using the script in the guide videos (BM captions + intro/outro).
`v1..v6-descript.m4a` are the exported voice tracks. Start second of each line, from the Descript transcript:

    signin  0,9,14,16,23,30,37,39,43
    inspect 0,7,10,17,18,24,29,35,41,46,53,56,64,71,77,82,88,96,102
    share   0,8,11,14,22,26,31,36,39,45,47,53
    check   0,9,13,16,22,26,41,50,57,63,69,71,78
    verify  0,8,11,13,19,22,29,37,38,45,48,56
    pdf     0,8,14,21,24,28

To rebuild after the screens change: `LANGS=bm python3 tests/make_videos.py` (records the BM screens into /tmp/micvid/bm),
then for each video convert the m4a to a 24 kHz mono wav and run
`python3 tests/bm_voice/build_bm.py <key> <wav> <starts> videos/v<N>-<key>-bm.mp4`.
If a screen's wording changes, the Malay line must be regenerated in Descript first.
