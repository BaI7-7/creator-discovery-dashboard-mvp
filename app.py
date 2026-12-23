import re
from collections import Counter
from typing import Any

import pandas as pd
import requests
import streamlit as st

YOUTUBE_API = "https://www.googleapis.com/youtube/v3"
STOP_WORDS = {
    "about", "after", "again", "also", "because", "before", "being", "between",
    "could", "from", "have", "into", "just", "more", "most", "only", "other",
    "over", "said", "some", "than", "that", "their", "them", "then", "there",
    "these", "they", "this", "those", "through", "under", "very", "what", "when",
    "where", "which", "while", "with", "would", "your", "the", "and", "for", "are",
    "was", "were", "you", "our", "out", "not", "but", "how", "why", "who", "can",
    "all", "its", "his", "her", "she", "him", "has", "had", "will", "one", "two",
    "new", "get", "got", "make", "made", "use", "using", "video", "videos",
}


def youtube_get(path: str, api_key: str, **params: Any) -> dict[str, Any]:
    response = requests.get(
        f"{YOUTUBE_API}/{path}",
        params={**params, "key": api_key},
        timeout=20,
    )
    if not response.ok:
        try:
            detail = response.json().get("error", {}).get("message", response.text)
        except ValueError:
            detail = response.text
        raise RuntimeError(f"YouTube API error ({response.status_code}): {detail}")
    return response.json()


def search_youtube(api_key: str, query: str, limit: int, region: str) -> pd.DataFrame:
    search_data = youtube_get(
        "search",
        api_key,
        part="snippet",
        type="video",
        q=query,
        maxResults=limit,
        regionCode=region or None,
        order="relevance",
    )
    items = search_data.get("items", [])
    video_ids = [item.get("id", {}).get("videoId") for item in items]
    video_ids = [value for value in video_ids if value]
    if not video_ids:
        return pd.DataFrame()

    channel_ids = list(
        dict.fromkeys(item.get("snippet", {}).get("channelId") for item in items)
    )
    channel_ids = [value for value in channel_ids if value]
    channels: dict[str, dict[str, Any]] = {}
    for start in range(0, len(channel_ids), 50):
        result = youtube_get(
            "channels",
            api_key,
            part="snippet,statistics",
            id=",".join(channel_ids[start : start + 50]),
        )
        for channel in result.get("items", []):
            channels[channel["id"]] = channel

    video_result = youtube_get(
        "videos", api_key, part="snippet,statistics", id=",".join(video_ids)
    )
    videos = {video["id"]: video for video in video_result.get("items", [])}

    rows = []
    for item in items:
        video_id = item.get("id", {}).get("videoId")
        video = videos.get(video_id, {})
        snippet = video.get("snippet", item.get("snippet", {}))
        channel_id = snippet.get("channelId")
        channel = channels.get(channel_id, {})
        channel_snippet = channel.get("snippet", {})
        channel_stats = channel.get("statistics", {})
        video_stats = video.get("statistics", {})
        rows.append(
            {
                "platform": "YouTube",
                "creator": channel_snippet.get("title") or snippet.get("channelTitle", ""),
                "channel_id": channel_id,
                "subscribers": channel_stats.get("subscriberCount"),
                "subscribers_hidden": channel_stats.get("hiddenSubscriberCount", False),
                "video_title": snippet.get("title", ""),
                "published_at": snippet.get("publishedAt", ""),
                "views": video_stats.get("viewCount"),
                "likes": video_stats.get("likeCount"),
                "video_url": f"https://www.youtube.com/watch?v={video_id}",
                "description": snippet.get("description", ""),
            }
        )
    return pd.DataFrame(rows)


def extract_topics(texts: list[str], limit: int = 12) -> list[tuple[str, int]]:
    counts: Counter[str] = Counter()
    for text in texts:
        for token in re.findall(r"[\u3400-\u9fff]{2,}|[A-Za-z][A-Za-z'-]{2,}", str(text).lower()):
            if token not in STOP_WORDS and not token.startswith("http"):
                counts[token] += 1
    return counts.most_common(limit)


def render_analysis(frame: pd.DataFrame, text_columns: list[str]) -> None:
    texts = []
    for column in text_columns:
        if column in frame:
            texts.extend(frame[column].fillna("").astype(str).tolist())
    topics = extract_topics(texts)
    if topics:
        st.subheader("常见主题词")
        st.dataframe(
            pd.DataFrame(topics, columns=["主题词", "出现次数"]),
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.info("没有足够的标题、描述或字幕文本可供主题分析。")


def show_results(frame: pd.DataFrame, text_columns: list[str]) -> None:
    if frame.empty:
        st.info("没有找到结果。试试更具体或更宽泛的关键词。")
        return
    st.metric("视频数", len(frame))
    render_analysis(frame, text_columns)
    st.subheader("发现的创作者与视频")
    st.dataframe(frame.drop(columns=["description"], errors="ignore"), hide_index=True, use_container_width=True)
    st.download_button(
        "下载 CSV",
        data=frame.to_csv(index=False).encode("utf-8-sig"),
        file_name="creator_discovery.csv",
        mime="text/csv",
    )


st.set_page_config(page_title="创作者发现与分析", page_icon="🔎", layout="wide")
st.title("创作者发现与视频内容分析")
st.caption("使用官方 YouTube Data API 搜索公开视频；TikTok 数据通过你有权使用的 CSV 导入。")

with st.sidebar:
    st.header("YouTube 搜索")
    api_key = st.text_input("YouTube Data API Key", type="password", help="密钥仅用于当前搜索请求，不会保存到应用中。")
    query = st.text_input("风格 / 类型关键词", placeholder="例如：极简生活、户外露营、护肤测评")
    region = st.text_input("地区代码（可选）", value="", max_chars=2, placeholder="US、JP、SG")
    result_limit = st.slider("结果数量", min_value=5, max_value=25, value=10)
    search_clicked = st.button("搜索 YouTube", type="primary", use_container_width=True)

if search_clicked:
    if not api_key or not query.strip():
        st.error("请输入 API Key 和搜索关键词。")
    else:
        try:
            with st.spinner("正在搜索公开视频并读取频道统计数据…"):
                st.session_state["youtube_results"] = search_youtube(
                    api_key, query.strip(), result_limit, region.strip().upper()
                )
        except (requests.RequestException, RuntimeError, ValueError) as error:
            st.error(str(error))

if "youtube_results" in st.session_state:
    st.header("YouTube 搜索结果")
    show_results(st.session_state["youtube_results"], ["video_title", "description"])

st.divider()
st.header("TikTok / 其他平台 CSV 导入")
st.write("由于 TikTok 官方搜索及研究接口有资格和权限限制，此 MVP 不会绕过登录或反爬机制。导入你有权获取的数据，字段可包含创作者、粉丝数、视频描述和字幕。")
upload = st.file_uploader("选择 CSV 文件", type=["csv"])
if upload is not None:
    try:
        imported = pd.read_csv(upload)
        if imported.empty:
            st.info("CSV 中没有数据行。")
        else:
            st.subheader("导入数据")
            st.dataframe(imported, hide_index=True, use_container_width=True)
            render_analysis(imported, ["video_title", "description", "transcript", "caption", "content"])
            st.download_button(
                "下载导入数据",
                data=imported.to_csv(index=False).encode("utf-8-sig"),
                file_name="imported_creator_data.csv",
                mime="text/csv",
            )
    except (UnicodeDecodeError, pd.errors.ParserError, ValueError) as error:
        st.error(f"无法读取 CSV：{error}")
