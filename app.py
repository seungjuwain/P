import time
import pandas as pd
import streamlit as st

st.set_page_config(page_title="P 제어 시뮬레이터", layout="wide")
st.title("🌡️ 비례대(Proportional Band) 기반 P 제어 실시간 시뮬레이터")

# 1. 사이드바 파라미터 설정 (실시간 변경 가능)
with st.sidebar:
  st.header("제어 파라미터")
  S = st.slider("설정값 (S)", min_value=0.0, max_value=100.0, value=50.0, step=1.0)
  P = st.slider(
      "비례대 절반 크기 (P)", min_value=0.0, max_value=30.0, value=10.0, step=0.5
  )
  cooling = st.slider(
      "자연 냉각 속도 (외란)", min_value=0.2, max_value=1.8, value=1.0, step=0.1
  )
  window_size = st.slider(
      "그래프 표시 시간 폭 (초)", min_value=20, max_value=200, value=60, step=10
  )

  col1, col2 = st.columns(2)
  run = col1.toggle("시뮬레이션 실행", value=True)
  if col2.button("초기화"):
    st.session_state.clear()
    st.rerun()

# 2. 상태 변수 초기화 (새로고침되어도 값 유지)
if "T" not in st.session_state:
  st.session_state.T = 5.0
  st.session_state.time_step = 0
  st.session_state.history = pd.DataFrame(
      columns=["Time", "Temp", "Setpoint", "Upper", "Lower", "Output_H"]
  )

# 3. 화면 레이아웃 (메트릭 + 차트 영역)
metric_col1, metric_col2, metric_col3 = st.columns(3)
m_temp = metric_col1.empty()
m_out = metric_col2.empty()
m_band = metric_col3.empty()

chart_placeholder = st.empty()
output_chart_placeholder = st.empty()

# 4. 실시간 제어 루프
if run:
  T = st.session_state.T
  t = st.session_state.time_step

  # 작성하신 P 제어 로직
  if P == 0:
    H = 1.0 if T < S else 0.0
  elif T < S - P:
    H = 1.0
  elif T > S + P:
    H = 0.0
  else:
    H = (P + S - T) / (2 * P)

  # 물리 모델 업데이트 (자연 냉각 반영)
  T += -cooling + cooling * H
  t += 1

  # 상태 저장
  st.session_state.T = T
  st.session_state.time_step = t

  new_row = pd.DataFrame({
      "Time": [t],
      "Temp": [T],
      "Setpoint": [S],
      "Upper": [S + P],
      "Lower": [S - P],
      "Output_H": [H * 100],  # % 단위로 변환
  })
  st.session_state.history = pd.concat(
      [st.session_state.history, new_row], ignore_index=True
  )

# 5. 시각화 렌더링 (최근 window_size만큼 X축이 실시간으로 이동)
df = st.session_state.history.tail(window_size)

if not df.empty:
  latest = df.iloc[-1]
  m_temp.metric("현재 온도 (T)", f"{latest['Temp']:.2f} °C", f"{latest['Temp'] - S:.2f} °C")
  m_out.metric("히터 출력 (H)", f"{latest['Output_H']:.1f} %")
  m_band.metric("비례대 구간", f"{S - P:.1f} ~ {S + P:.1f} °C")

  with chart_placeholder.container():
    st.subheader("실시간 온도 변화 (T) 및 비례대")
    st.line_chart(
        df.set_index("Time")[["Temp", "Setpoint", "Upper", "Lower"]],
        color=["#FF4B4B", "#00CC96", "#888888", "#888888"],
    )

  with output_chart_placeholder.container():
    st.subheader("제어 출력 H (%)")
    st.line_chart(df.set_index("Time")[["Output_H"]], color=["#FFA500"])

# 6. 1초 간격으로 화면 갱신
if run:
  time.sleep(0.5)  # 실제 1초보다 0.5초 주기로 돌리면 반응성이 더 부드럽습니다
  st.rerun()
