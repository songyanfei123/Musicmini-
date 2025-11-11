
import streamlit as st
import requests
import re

st.set_page_config(page_title="Last.fm Explorer — Streamlit", page_icon="🎧", layout="wide")

try:
    with open("styles.css", "r", encoding="utf-8") as fcss:
        st.markdown(f"<style>{fcss.read()}</style>", unsafe_allow_html=True)
except Exception:
    pass

BASE_URL = "https://ws.audioscrobbler.com/2.0/"

def call_lastfm(method: str, api_key: str, **params):
    q = dict(method=method, api_key=api_key, format="json", **params)
    try:
        r = requests.get(BASE_URL, params=q, timeout=12)
        r.raise_for_status()
        data = r.json()
        if "error" in data:
            st.error(f"Last.fm error {data.get('error')}: {data.get('message')}")
            return {}
        return data
    except Exception as e:
        st.error(f"Request failed: {e}")
        return {}

def image_from(item, default="https://lastfm.freetls.fastly.net/i/u/300x300/2a96cbd8b46e442fc41c2b86b821562f.png"):
    imgs = item.get("image", []) if isinstance(item, dict) else []
    for choice in ("extralarge", "mega", "large", "medium", "small"):
        for im in imgs:
            if im.get("size") == choice and im.get("#text"):
                return im.get("#text")
    return default

def format_number(x):
    try:
        x = int(x)
        if x >= 1_000_000:
            return f"{x/1_000_000:.1f}M"
        if x >= 1_000:
            return f"{x/1_000:.1f}k"
        return str(x)
    except Exception:
        return str(x)

def card(title, subtitle, img, href=None, extra=None):
    btn_html = f'<a class="btn" href="{href}" target="_blank">Open on Last.fm</a>' if href else ""
    extra_html = extra or ""
    st.markdown(
        f"""
        <div class="card">
            <div class="card-img" style="background-image:url('{img}')"></div>
            <div class="card-body">
                <div class="card-title">{title}</div>
                <div class="card-sub">{subtitle}</div>
                <div class="card-actions">{btn_html}</div>
                {extra_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.sidebar.markdown("## 🔑 API Credentials")
hide = st.sidebar.checkbox("Hide API Key", value=True)
api_key_input_type = "password" if hide else "default"
api_key = st.sidebar.text_input("Last.fm API Key", type=api_key_input_type, placeholder="YOUR_LASTFM_KEY", key="api_key_field")
started = st.sidebar.button("Start")
if started and api_key:
    st.session_state["api_key"] = api_key

st.sidebar.markdown("## 🔎 Query Settings")
keyword = st.sidebar.text_input("Keyword (artist / track / tag)", placeholder="e.g., Taylor Swift, lo-fi, jazz")
country = st.sidebar.text_input("Country (for geo charts)", placeholder="e.g., Korea, United States, Japan")
limit = st.sidebar.slider("Results to fetch", 10, 100, 30, step=5)

st.markdown("# Week 10 Open API — Last.fm Explorer  \n**• wang xinru**")
if "api_key" not in st.session_state:
    st.info("👉 Please enter your Last.fm API key in the left sidebar, then click **Start**.")
    st.stop()
API_KEY = st.session_state["api_key"]

tab1, tab2, tab3, tab4, tab5 = st.tabs(["✨ Discover", "👩‍🎤 Artist", "🎵 Track", "📈 Charts", "ℹ️ About"])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Top Artists (Global)")
        data = call_lastfm("chart.gettopartists", API_KEY, limit=limit)
        for a in data.get("artists", {}).get("artist", []):
            card(
                title=a.get("name","(unknown)"),
                subtitle=f"Listeners: {format_number(a.get('listeners','-'))} | Playcount: {format_number(a.get('playcount','-'))}",
                img=image_from(a),
                href=a.get("url"),
            )
    with c2:
        st.subheader("Top Tracks (Global)")
        data = call_lastfm("chart.gettoptracks", API_KEY, limit=limit)
        for t in data.get("tracks", {}).get("track", []):
            artist_name = t.get("artist", {}).get("name", "")
            card(
                title=t.get("name","(unknown)"),
                subtitle=f"Artist: {artist_name} | Listeners: {format_number(t.get('listeners','-'))}",
                img=image_from(t),
                href=t.get("url"),
            )

with tab2:
    st.subheader("Search Artist")
    q = st.text_input("Artist name", value=keyword or "")
    max_show = st.slider("Max items to show", 1, 30, 10, 1)
    if st.button("Search Artist") and q:
        data = call_lastfm("artist.search", API_KEY, artist=q, limit=limit)
        matches = data.get("results", {}).get("artistmatches", {}).get("artist", [])
        if isinstance(matches, dict):
            matches = [matches]
        count = 0
        for a in matches:
            name = a.get("name","")
            if not name:
                continue
            info = call_lastfm("artist.getinfo", API_KEY, artist=name, autocorrect=1)
            art = info.get("artist", {}) if info else {}
            listeners = format_number(art.get("stats", {}).get("listeners","-"))
            playcount = format_number(art.get("stats", {}).get("playcount","-"))
            summary = re.sub(r"<[^>]+>", "", art.get("bio", {}).get("summary","")).strip()
            tags = art.get("tags", {}).get("tag", []) if isinstance(art.get("tags", {}), dict) else []
            similar = art.get("similar", {}).get("artist", []) if isinstance(art.get("similar", {}), dict) else []
            extra_html = ""
            if summary:
                extra_html += f'<div class="bio">{summary}</div>'
            if tags:
                pills = "".join([f'<span class="pill">{t.get("name")}</span>' for t in tags[:6]])
                extra_html += f'<div class="pill-group">{pills}</div>'
            if similar:
                extra_html += "<div class=\"small-note\">Similar: " + ", ".join([s.get("name","") for s in similar[:6]]) + "</div>"
            card(
                title=name,
                subtitle=f"Listeners: {listeners} • Playcount: {playcount}",
                img=image_from(art) or image_from(a),
                href=art.get("url") or a.get("url"),
                extra=extra_html
            )
            count += 1
            if count >= max_show:
                break

with tab3:
    st.subheader("Search Track")
    tq = st.text_input("Track keyword", value=keyword or "")
    if st.button("Search Track") and tq:
        data = call_lastfm("track.search", API_KEY, track=tq, limit=limit)
        matches = data.get("results", {}).get("trackmatches", {}).get("track", [])
        if isinstance(matches, dict):
            matches = [matches]
        for t in matches:
            card(
                title=t.get("name","(unknown)"),
                subtitle=f"Artist: {t.get('artist','')}",
                img=image_from(t),
                href=t.get("url"),
            )

with tab4:
    st.subheader("Charts by Tag / Country")
    c11, c22 = st.columns(2)
    with c11:
        tag = st.text_input("Music tag (genre/mood)", placeholder="e.g., k-pop, jazz, lo-fi, indie")
        if st.button("Top Tracks by Tag") and tag:
            data = call_lastfm("tag.gettoptracks", API_KEY, tag=tag, limit=limit)
            for t in data.get("tracks", {}).get("track", []):
                card(
                    title=t.get("name","(unknown)"),
                    subtitle=f"Artist: {t.get('artist', {}).get('name','')}",
                    img=image_from(t),
                    href=t.get("url"),
                )
    with c22:
        geo = st.text_input("Country for Geo Charts", value=country or "", placeholder="e.g., Korea, United States")
        if st.button("Top Tracks by Country") and geo:
            data = call_lastfm("geo.gettoptracks", API_KEY, country=geo, limit=limit)
            for t in data.get("tracks", {}).get("track", []):
                card(
                    title=t.get("name","(unknown)"),
                    subtitle=f"Artist: {t.get('artist', {}).get('name','')} | Listeners: {t.get('listeners','-')}",
                    img=image_from(t),
                    href=t.get("url"),
                )

with tab5:
    st.markdown("### About this App")
    st.write("- **Stack**: Streamlit + Last.fm Web API")
    st.write("- **Artist search** now shows: image + bio + tags + similar artists")
    st.code("https://www.last.fm/api", language="text")
