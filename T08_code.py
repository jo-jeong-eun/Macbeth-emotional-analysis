"""
기말 프로젝트 최종 코드 (8번 팀 / 영문과팀)
주제: 셰익스피어 희곡 <맥베스(Macbeth)> 속 주요 인물의 감정선과 언어적 특징 분석
팀원: 조정은 (202602147), 허서은 (202602149)
실행 방법: streamlit run T08_code.py
"""

import re
import urllib.request
from collections import Counter

import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

# ---------------------------------------------------------
# 0. 페이지 및 시각화 기본 설정
# ---------------------------------------------------------
st.set_page_config(
    page_title="Macbeth 텍스트 및 감정선 분석 대시보드",
    page_icon="📖",
    layout="wide",
)

# ---------------------------------------------------------
# 1. 데이터 수집 (Project Gutenberg 원문 로드)
# ---------------------------------------------------------
GUTENBERG_URL = "https://www.gutenberg.org/cache/epub/1533/pg1533.txt"

# 인터넷 연결이 원활하지 않거나 테스트 환경일 때를 대비한 핵심 대사 백업 데이터
FALLBACK_DIALOGUES = [
    {"act": "Act I", "scene": "Scene 5", "speaker": "Lady Macbeth", "dialogue": "Glamis thou art, and Cawdor, and shalt be what thou art promised. Yet do I fear thy nature; it is too full o' the milk of human kindness to catch the nearest way."},
    {"act": "Act I", "scene": "Scene 5", "speaker": "Lady Macbeth", "dialogue": "Come, you spirits that tend on mortal thoughts, unsex me here, and fill me from the crown to the toe top-full of direst cruelty!"},
    {"act": "Act I", "scene": "Scene 7", "speaker": "Macbeth", "dialogue": "If it were done when 'tis done, then 'twere well it were done quickly. If the assassination could trammel up the consequence, and catch with his surcease success."},
    {"act": "Act I", "scene": "Scene 7", "speaker": "Lady Macbeth", "dialogue": "Was the hope drunk wherein you dressed yourself? Hath it slept since? And wakes it now, to look so green and pale at what it did so freely?"},
    {"act": "Act II", "scene": "Scene 1", "speaker": "Macbeth", "dialogue": "Is this a dagger which I see before me, the handle toward my hand? Come, let me clutch thee. I have thee not, and yet I see thee still."},
    {"act": "Act II", "scene": "Scene 2", "speaker": "Macbeth", "dialogue": "Methought I heard a voice cry, Sleep no more! Macbeth does murder sleep, the innocent sleep, sleep that knits up the ravelled sleave of care."},
    {"act": "Act II", "scene": "Scene 2", "speaker": "Lady Macbeth", "dialogue": "My hands are of your colour, but I shame to wear a heart so white. A little water clears us of this deed: how easy is it then!"},
    {"act": "Act III", "scene": "Scene 2", "speaker": "Macbeth", "dialogue": "O, full of scorpions is my mind, dear wife! Thou know'st that Banquo, and his Fleance, lives."},
    {"act": "Act III", "scene": "Scene 2", "speaker": "Lady Macbeth", "dialogue": "Nought's had, all's spent, where our desire is got without content: 'tis safer to be that which we destroy than by destruction dwell in doubtful joy."},
    {"act": "Act III", "scene": "Scene 4", "speaker": "Macbeth", "dialogue": "Blood hath been shed ere now, i' the olden time, ere humane statute purged the gentle weal. The time has been, that, when the brains were out, the man would die."},
    {"act": "Act IV", "scene": "Scene 1", "speaker": "Macbeth", "dialogue": "Be bloody, bold, and resolute; laugh to scorn the power of man, for none of woman born shall harm Macbeth."},
    {"act": "Act IV", "scene": "Scene 1", "speaker": "Macbeth", "dialogue": "From this moment the very firstlings of my heart shall be the firstlings of my hand."},
    {"act": "Act V", "scene": "Scene 1", "speaker": "Lady Macbeth", "dialogue": "Out, damned spot! out, I say! Hell is murky! Fie, my lord, fie! a soldier, and afeard? What need we fear who knows it, when none can call our power to account?"},
    {"act": "Act V", "scene": "Scene 1", "speaker": "Lady Macbeth", "dialogue": "Here's the smell of the blood still: all the perfumes of Arabia will not sweeten this little hand. Oh, oh, oh!"},
    {"act": "Act V", "scene": "Scene 3", "speaker": "Macbeth", "dialogue": "I have lived long enough: my way of life is fall'n into the sear, the yellow leaf; and that which should accompany old age, as honour, love, obedience, troops of friends, I must not look to have."},
    {"act": "Act V", "scene": "Scene 5", "speaker": "Macbeth", "dialogue": "Tomorrow, and tomorrow, and tomorrow, creeps in this petty pace from day to day to the last syllable of recorded time. Out, out, brief candle! Life's but a walking shadow."},
]


@st.cache_data(show_spinner=False)
def load_and_parse_macbeth():
    """Project Gutenberg에서 맥베스 원문을 다운로드하여 대사를 구조화합니다."""
    try:
        request = urllib.request.Request(
            GUTENBERG_URL, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            raw_text = response.read().decode("utf-8")

        # Gutenberg 헤더/푸터 제거
        start_match = re.search(r"ACT I", raw_text)
        end_match = re.search(r"\*\*\* END OF THE PROJECT GUTENBERG EBOOK", raw_text)
        if start_match:
            end_position = end_match.start() if end_match else len(raw_text)
            raw_text = raw_text[start_match.start():end_position]

        lines = raw_text.splitlines()
        records = []
        current_act = "Act I"
        current_scene = "Scene 1"
        current_speaker = None
        buffer = []
        act_map = {"I": "Act I", "II": "Act II", "III": "Act III", "IV": "Act IV", "V": "Act V"}

        def flush_buffer():
            if current_speaker in ("Macbeth", "Lady Macbeth") and buffer:
                dialogue_text = " ".join(buffer)
                dialogue_text = re.sub(r"\[.*?\]", "", dialogue_text)
                dialogue_text = re.sub(r"\s+", " ", dialogue_text).strip()
                if dialogue_text:
                    records.append({
                        "act": current_act,
                        "scene": current_scene,
                        "speaker": current_speaker,
                        "dialogue": dialogue_text,
                    })

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            # 막(ACT) 감지
            act_match = re.match(r"^ACT\s+(I|II|III|IV|V)\b", stripped)
            if act_match:
                flush_buffer()
                buffer = []
                current_speaker = None
                current_act = act_map.get(act_match.group(1), current_act)
                continue

            # 장(SCENE) 감지
            scene_match = re.match(r"^SCENE\s+([IVX]+)\b", stripped)
            if scene_match:
                flush_buffer()
                buffer = []
                current_speaker = None
                current_scene = f"Scene {scene_match.group(1)}"
                continue

            # 화자 감지
            speaker_match = re.match(r"^(MACBETH|LADY MACBETH)\.\s*(.*)", stripped)
            if speaker_match:
                flush_buffer()
                buffer = []
                raw_speaker = speaker_match.group(1)
                current_speaker = "Macbeth" if raw_speaker == "MACBETH" else "Lady Macbeth"
                remaining_text = speaker_match.group(2).strip()
                if remaining_text:
                    buffer.append(remaining_text)
                continue

            # 다른 화자 등장 시 버퍼 비우기
            other_speaker_match = re.match(r"^[A-Z][A-Z\s]{2,}\.\s*", stripped)
            if other_speaker_match:
                flush_buffer()
                buffer = []
                current_speaker = None
                continue

            if current_speaker:
                buffer.append(stripped)

        flush_buffer()
        dataframe = pd.DataFrame(records)
        if len(dataframe) < 10:
            raise ValueError("파싱된 대사 수가 부족합니다.")
        return dataframe, "Project Gutenberg 원문 실시간 수집 (eBook #1533)"

    except Exception:
        return pd.DataFrame(FALLBACK_DIALOGUES), "내장 샘플 원문 데이터 (오프라인 백업 모드)"


# ---------------------------------------------------------
# 2. 텍스트 전처리 및 감성/어휘 분석 엔진
# ---------------------------------------------------------
STOPWORDS = {
    "the", "and", "to", "of", "i", "a", "in", "that", "is", "you", "my", "it",
    "with", "not", "be", "this", "for", "but", "have", "thou", "thy", "thee",
    "what", "as", "his", "he", "so", "are", "we", "me", "all", "on", "do",
    "from", "no", "by", "at", "which", "or", "if", "our", "will", "would",
    "your", "they", "them", "their", "shall", "yet", "now", "when", "then",
    "more", "had", "has", "was", "were", "been", "an", "can", "may", "upon",
    "o", "tis", "twas", "ye", "hath", "doth", "art", "shalt", "let", "come",
    "say", "make", "give", "take", "see", "know", "look", "out", "up", "into",
}

# 영어 감정 사전 (긍정/부정 및 세부 정서)
SENTIMENT_LEXICON = {
    # 긍정/권력/의지 (+1)
    "king": 1.0, "crown": 1.2, "great": 1.0, "glory": 1.2, "honour": 1.1,
    "noble": 1.0, "worthy": 1.0, "brave": 1.1, "bold": 1.0, "resolute": 1.1,
    "success": 1.2, "hope": 0.9, "joy": 1.3, "content": 0.9, "peace": 1.0,
    "love": 1.2, "sweet": 1.0, "gentle": 0.8, "innocent": 0.9, "good": 0.8,
    "welcome": 0.9, "hail": 1.0, "triumph": 1.2, "power": 0.8, "sovereign": 1.0,
    # 부정/두려움/죄책감/파멸 (-1)
    "blood": -1.3, "bloody": -1.4, "murder": -1.6, "kill": -1.5, "death": -1.5,
    "die": -1.4, "dead": -1.4, "fear": -1.3, "afeard": -1.3, "fears": -1.3,
    "dagger": -1.3, "horror": -1.5, "terrible": -1.4, "direst": -1.5, "cruelty": -1.5,
    "damned": -1.5, "hell": -1.5, "murky": -1.2, "dark": -1.1, "night": -0.8,
    "sleep": -0.6, "scorpions": -1.4, "guilt": -1.5, "shame": -1.3, "pale": -1.0,
    "shadow": -1.1, "sorrow": -1.3, "grief": -1.4, "weep": -1.2, "tears": -1.2,
    "foul": -1.3, "wicked": -1.4, "sin": -1.4, "evil": -1.5, "witch": -1.1,
    "ghost": -1.2, "bleed": -1.3, "bleeding": -1.3, "wound": -1.2, "destruction": -1.5,
    "doubtful": -1.0, "strange": -0.8, "mad": -1.3, "false": -1.1, "betray": -1.4,
}

EMOTION_CATEGORIES = {
    "두려움/불안 (Fear)": {"fear", "fears", "afeard", "horror", "terrible", "pale", "doubtful", "strange", "ghost", "shadow", "scorpions"},
    "분노/잔혹성 (Anger/Cruelty)": {"blood", "bloody", "murder", "kill", "dagger", "cruelty", "direst", "destruction", "bleed", "bleeding", "wound"},
    "죄책감/슬픔 (Guilt/Sorrow)": {"sleep", "damned", "hell", "murky", "guilt", "shame", "sorrow", "grief", "weep", "tears", "sin", "foul"},
    "권력/야망 (Ambition/Power)": {"king", "crown", "power", "sovereign", "great", "glory", "honour", "success", "bold", "resolute", "hail", "noble"},
}


def tokenize(text):
    words = re.findall(r"[a-z]+", text.lower())
    return [word for word in words if len(word) > 2 and word not in STOPWORDS]


def analyze_dataframe(dataframe):
    dataframe = dataframe.copy()
    dataframe["tokens"] = dataframe["dialogue"].apply(tokenize)
    dataframe["word_count"] = dataframe["tokens"].apply(len)

    def calc_sentiment(tokens):
        if not tokens:
            return 0.0
        scores = [SENTIMENT_LEXICON.get(word, 0.0) for word in tokens]
        matched_scores = [score for score in scores if score != 0.0]
        if not matched_scores:
            return 0.0
        return round(sum(matched_scores) / len(matched_scores), 3)

    def count_emotions(tokens):
        counts = {category: 0 for category in EMOTION_CATEGORIES}
        for word in tokens:
            for emotion, vocabulary in EMOTION_CATEGORIES.items():
                if word in vocabulary:
                    counts[emotion] += 1
        return pd.Series(counts)

    dataframe["sentiment_score"] = dataframe["tokens"].apply(calc_sentiment)
    dataframe["sentiment_label"] = dataframe["sentiment_score"].apply(
        lambda score: "긍정/의지 (Positive)" if score > 0.1
        else ("부정/갈등 (Negative)" if score < -0.1 else "중립 (Neutral)")
    )
    emotion_dataframe = dataframe["tokens"].apply(count_emotions)
    dataframe = pd.concat([dataframe, emotion_dataframe], axis=1)
    return dataframe


# ---------------------------------------------------------
# 3. Streamlit UI 및 시각화 대시보드
# ---------------------------------------------------------
def main():
    st.title("📖 셰익스피어 〈맥베스(Macbeth)〉 인물 감정선 및 언어적 특징 분석")
    st.caption("8번 영문과팀 (조정은 · 허서은) | 데이터 기반 영미문학 텍스트 분석 대시보드")

    raw_df, source_info = load_and_parse_macbeth()
    df = analyze_dataframe(raw_df)

    # 사이드바 컨트롤
    st.sidebar.header("분석 옵션 설정")
    st.sidebar.info(f"**데이터 출처:**\n{source_info}")

    selected_speaker = st.sidebar.selectbox(
        "1. 분석 인물 선택",
        options=["전체 비교 (Macbeth vs Lady Macbeth)", "Macbeth", "Lady Macbeth"],
    )

    all_acts = ["Act I", "Act II", "Act III", "Act IV", "Act V"]
    selected_acts = st.sidebar.multiselect(
        "2. 서사 구간(Act) 선택",
        options=all_acts,
        default=all_acts,
    )

    if not selected_acts:
        st.warning("최소 1개 이상의 막(Act)을 선택해 주세요.")
        return

    filtered_df = df[df["act"].isin(selected_acts)]
    if selected_speaker != "전체 비교 (Macbeth vs Lady Macbeth)":
        filtered_df = filtered_df[filtered_df["speaker"] == selected_speaker]

    # 상단 KPI 요약 지표
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("분석 대사 수", f"{len(filtered_df):,} 개")
    col2.metric("총 유효 어휘 수", f"{filtered_df['word_count'].sum():,} 단어")
    avg_sentiment = filtered_df["sentiment_score"].mean() if len(filtered_df) > 0 else 0.0
    col3.metric("평균 감성 지수", f"{avg_sentiment:+.3f}")
    negative_ratio = (filtered_df["sentiment_score"] < -0.1).mean() * 100 if len(filtered_df) > 0 else 0.0
    col4.metric("부정 정서 대사 비율", f"{negative_ratio:.1f}%")

    st.divider()

    # 탭 구성
    tab1, tab2, tab3, tab4 = st.tabs([
        "막(Act)별 감정 변화 추이",
        "핵심 어휘 및 빈도 분석",
        "Macbeth vs Lady Macbeth 비교",
        "원문 대사 및 분석 데이터 탐색",
    ])

    # 탭 1: 감정 변화 시각화
    with tab1:
        st.subheader("서사 전개(Act I ~ V)에 따른 인물별 감정 변화 추이")
        trend_df = (
            df[df["act"].isin(selected_acts)]
            .groupby(["act", "speaker"])["sentiment_score"]
            .mean()
            .unstack()
            .reindex(selected_acts)
        )

        fig, ax = plt.subplots(figsize=(9, 4))
        for speaker in trend_df.columns:
            if selected_speaker == "전체 비교 (Macbeth vs Lady Macbeth)" or speaker == selected_speaker:
                marker = "o" if speaker == "Macbeth" else "s"
                ax.plot(trend_df.index, trend_df[speaker], marker=marker, linewidth=2.5, label=speaker)
        ax.axhline(0, color="gray", linestyle="--", linewidth=1)
        ax.set_title("Average Sentiment Score Across Acts", fontsize=13, fontweight="bold")
        ax.set_xlabel("Narrative Progression (Act)")
        ax.set_ylabel("Sentiment Score (-: Negative / +: Positive)")
        ax.legend()
        ax.grid(alpha=0.3)
        st.pyplot(fig)

        st.markdown(
            "> **문학적 해석 포인트:** 서사 초기(Act I)에는 권력과 왕위에 대한 야망으로 긍정·의지적 어휘가 혼재하나, "
            "덩컨 왕 시해(Act II) 이후 두 인물 모두 두려움·죄책감·피(blood)와 관련된 부정 정서 지수가 급격히 심화됩니다."
        )

    # 탭 2: 핵심 어휘 분석
    with tab2:
        st.subheader("인물별 빈출 핵심 어휘 Top 15")
        all_tokens = [token for tokens in filtered_df["tokens"] for token in tokens]
        top_words = Counter(all_tokens).most_common(15)

        if top_words:
            words, counts = zip(*top_words)
            fig2, ax2 = plt.subplots(figsize=(9, 4.5))
            bars = ax2.barh(list(reversed(words)), list(reversed(counts)), color="#4A6FE3")
            ax2.set_title(f"Top 15 Frequent Words ({selected_speaker})", fontsize=13, fontweight="bold")
            ax2.set_xlabel("Frequency")
            ax2.grid(axis="x", alpha=0.3)
            for bar in bars:
                width = bar.get_width()
                ax2.text(width + 0.3, bar.get_y() + bar.get_height() / 2, f"{int(width)}", va="center", fontsize=9)
            st.pyplot(fig2)
        else:
            st.info("선택한 조건에 해당하는 어휘 데이터가 없습니다.")

    # 탭 3: 인물별 비교 분석
    with tab3:
        st.subheader("Macbeth vs Lady Macbeth 세부 정서 분포 비교")
        comparison_df = (
            df[df["act"].isin(selected_acts)]
            .groupby("speaker")[list(EMOTION_CATEGORIES.keys())]
            .sum()
            .reindex(["Macbeth", "Lady Macbeth"], fill_value=0)
        )

        col_left, col_right = st.columns([1.3, 1])
        with col_left:
            fig3, ax3 = plt.subplots(figsize=(7, 4.2))
            comparison_df.T.plot(kind="bar", ax=ax3, color=["#2B4C7E", "#B83A4B"])
            ax3.set_title("Emotion Category Frequency by Character", fontsize=12, fontweight="bold")
            ax3.set_ylabel("Keyword Count")
            ax3.set_xticklabels(["Fear", "Anger/Cruelty", "Guilt/Sorrow", "Ambition/Power"], rotation=15)
            ax3.grid(axis="y", alpha=0.3)
            st.pyplot(fig3)

        with col_right:
            st.markdown("#### 정서 카테고리별 집계표")
            st.dataframe(comparison_df.T, use_container_width=True)
            st.markdown(
                "- **Macbeth:** 초기 내적 갈등과 두려움(Fear)에서 후반부 잔혹성·파멸로 이동\n"
                "- **Lady Macbeth:** 초반 권력·야망(Ambition) 주도 후 5막 몽유병 장면에서 죄책감(Guilt) 폭발"
            )

    # 탭 4: 원문 데이터 탐색
    with tab4:
        st.subheader("전처리 및 감성 분석 완료 데이터셋")
        display_columns = ["act", "scene", "speaker", "sentiment_score", "sentiment_label", "dialogue"]
        st.dataframe(filtered_df[display_columns], use_container_width=True, height=380)

        csv_data = filtered_df[display_columns].to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="분석 결과 CSV 다운로드",
            data=csv_data,
            file_name="T08_macbeth_analysis.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
