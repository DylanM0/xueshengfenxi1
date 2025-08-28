import streamlit as st
import pandas as pd
import tempfile
import os
import io
from datetime import datetime
import time
import pdfplumber
from extract_ultimate_final import extract_ultimate_final_grades, process_ultimate_table, assign_grades_by_classification_pattern, assign_ultimate_classification, fix_grade1_science_subjects, fix_subject_classification_errors
from grade_calculator import GradeCalculator

# 페이지 설정
st.set_page_config(
    page_title="대진대학교 학교생활기록부II 자동산출프로그램",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS 스타일링 - 다크모드 호환 및 컴팩트 레이아웃
st.markdown("""
<style>
    /* 다크모드 호환 메인 헤더 */
    .main-header {
        text-align: center;
        color: var(--text-color, #1f4e79);
        font-size: 2rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
        padding: 0.8rem;
        background: linear-gradient(90deg, rgba(227, 242, 253, 0.8) 0%, rgba(187, 222, 251, 0.8) 100%);
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    /* 다크모드 호환 설명 박스 */
    .description-box {
        background-color: var(--secondary-background-color, rgba(248, 249, 250, 0.8));
        color: var(--text-color, #333);
        padding: 0.8rem;
        border-radius: 8px;
        border-left: 4px solid #1f4e79;
        margin: 0.3rem 0;
        height: fit-content;
    }
    
    .description-box h3, .description-box h4 {
        color: var(--text-color, #1f4e79) !important;
        margin-bottom: 0.3rem !important;
    }
    
    .description-box p {
        color: var(--text-color, #333) !important;
        margin: 0.2rem 0 !important;
    }
    
    /* 업로드 섹션 */
    .upload-section {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.9) 0%, rgba(118, 75, 162, 0.9) 100%);
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        color: white;
        text-align: center;
    }
    
    .upload-section h3 {
        color: white !important;
        margin-bottom: 0.5rem !important;
    }
    
    /* 진행상황 컨테이너 */
    .progress-container {
        background-color: var(--secondary-background-color, rgba(255, 255, 255, 0.8));
        color: var(--text-color, #333);
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        margin: 0.5rem 0;
    }
    
    .progress-container h3 {
        color: var(--text-color, #333) !important;
    }
    
    /* 결과 카드 */
    .result-card {
        background: linear-gradient(135deg, rgba(116, 185, 255, 0.9) 0%, rgba(9, 132, 227, 0.9) 100%);
        padding: 1rem;
        border-radius: 8px;
        color: white;
        margin: 0.3rem;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    .result-card h2, .result-card h3, .result-card p {
        color: white !important;
        margin: 0.2rem 0 !important;
    }
    
    /* 메트릭 카드 */
    .metric-card {
        background-color: var(--secondary-background-color, rgba(255, 255, 255, 0.8));
        color: var(--text-color, #333);
        padding: 0.8rem;
        border-radius: 6px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        margin: 0.3rem 0;
    }
    
    /* 다운로드 버튼 */
    .download-button {
        background: linear-gradient(45deg, #56ab2f, #a8e6cf);
        color: white !important;
        padding: 0.4rem 0.8rem;
        border-radius: 4px;
        text-decoration: none;
        display: inline-block;
        margin: 0.2rem;
        font-weight: bold;
    }
    
    /* 테이블 스타일링 */
    .general-subject {
        background-color: rgba(232, 245, 232, 0.8) !important;
    }
    
    .career-subject {
        background-color: rgba(255, 243, 224, 0.8) !important;
    }
    
    .check-2025 {
        background-color: rgba(227, 242, 253, 0.8) !important;
        font-weight: bold;
    }
    
    .check-2026 {
        background-color: rgba(252, 228, 236, 0.8) !important;
        font-weight: bold;
    }
    
    /* 다크모드 전용 스타일 */
    @media (prefers-color-scheme: dark) {
        .main-header {
            color: #74b9ff !important;
            background: linear-gradient(90deg, rgba(116, 185, 255, 0.2) 0%, rgba(9, 132, 227, 0.2) 100%);
        }
        
        .description-box {
            background-color: rgba(40, 44, 52, 0.8) !important;
            color: #e6e6e6 !important;
            border-left-color: #74b9ff;
        }
        
        .description-box h3, .description-box h4 {
            color: #74b9ff !important;
        }
        
        .description-box p {
            color: #e6e6e6 !important;
        }
        
        .progress-container {
            background-color: rgba(40, 44, 52, 0.8) !important;
            color: #e6e6e6 !important;
        }
        
        .progress-container h3 {
            color: #74b9ff !important;
        }
        
        .metric-card {
            background-color: rgba(40, 44, 52, 0.8) !important;
            color: #e6e6e6 !important;
        }
    }
    
    /* 컴팩트 레이아웃을 위한 여백 조정 */
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 1rem !important;
    }
    
    .element-container {
        margin-bottom: 0.5rem !important;
    }
    
    /* 탭 스타일링 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        padding: 8px 16px;
    }
</style>
""", unsafe_allow_html=True)

def extract_grades_from_pdf(pdf_file, progress_bar, status_text):
    """PDF에서 성적 추출 (진행상황 표시)"""
    try:
        # 임시 파일로 저장
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(pdf_file.getvalue())
            tmp_file_path = tmp_file.name
        
        # PDF 페이지 수 확인
        with pdfplumber.open(tmp_file_path) as pdf:
            total_pages = len(pdf.pages)
        
        # 성적 추출 (진행상황 업데이트)
        all_subjects = []
        
        with pdfplumber.open(tmp_file_path) as pdf:
            status_text.text("PDF에서 모든 성적 데이터 궁극적 완벽 추출 시작...")
            time.sleep(0.5)
            
            for page_num, page in enumerate(pdf.pages, 1):
                status_text.text(f"페이지 {page_num} 처리 중...")
                progress_bar.progress(page_num / total_pages)
                time.sleep(0.2)  # 시각적 효과
                
                tables = page.extract_tables()
                
                for table_idx, table in enumerate(tables):
                    if not table or len(table) == 0:
                        continue
                    
                    subjects = process_ultimate_table(table, page_num, table_idx + 1)
                    if subjects:
                        all_subjects.extend(subjects)
        
        # 데이터 처리
        status_text.text("데이터 처리 중...")
        progress_bar.progress(0.9)
        
        if all_subjects:
            df = pd.DataFrame(all_subjects)
            df = assign_ultimate_classification(df)
            df = assign_grades_by_classification_pattern(df)
            df = fix_grade1_science_subjects(df)
            df = fix_subject_classification_errors(df)
            
            # 중복 제거
            df = df.drop_duplicates(subset=['학년', '학기', '교과', '과목'], keep='first')
            df = df[~df['교과'].isin(['기타', '포함)', '양', '덕포함)'])]
            
            # 학년을 정수형으로 변환
            if '학년' in df.columns:
                df['학년'] = df['학년'].astype(int)
            
            # 컬럼 순서 정리
            priority_cols = ['학년', '학기', '교과', '과목', '학점수', '원점수_평균', '성취도', '석차등급', '성취도별분포비율', '비고', '분류']
            meta_cols = ['페이지', '테이블번호', '테이블유형']
            
            final_cols = []
            for col in priority_cols + meta_cols:
                if col in df.columns:
                    final_cols.append(col)
            
            for col in sorted(df.columns):
                if col not in final_cols:
                    final_cols.append(col)
            
            df = df[final_cols]
            df = df.sort_values(['학년', '페이지', '테이블번호']).reset_index(drop=True)
        
        # 임시 파일 삭제
        os.unlink(tmp_file_path)
        
        status_text.text("추출 완료!")
        progress_bar.progress(1.0)
        
        return df
        
    except Exception as e:
        st.error(f"PDF 처리 중 오류가 발생했습니다: {str(e)}")
        return None

def create_download_link(df, filename, file_format='csv'):
    """다운로드 링크 생성"""
    if file_format == 'csv':
        csv = df.to_csv(index=False, encoding='utf-8-sig')
        b64 = pd.io.common.base64.b64encode(csv.encode('utf-8-sig')).decode()
        href = f'<a href="data:file/csv;base64,{b64}" download="{filename}.csv" class="download-button">📥 {filename}</a>'
    elif file_format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Sheet1')
        excel_data = output.getvalue()
        b64 = pd.io.common.base64.b64encode(excel_data).decode()
        href = f'<a href="data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{b64}" download="{filename}.xlsx" class="download-button">📥 {filename}</a>'
    
    return href

def main():
    # 메인 헤더
    st.markdown('<div class="main-header">🎓 대진대학교 학교생활기록부II 자동산출프로그램</div>', unsafe_allow_html=True)
    
    # 분석 완료 상태 확인
    analysis_complete = hasattr(st.session_state, 'analysis_complete') and st.session_state.analysis_complete
    
    # 분석이 완료되지 않은 경우에만 설명과 업로드 섹션 표시
    if not analysis_complete:
        # 설명 섹션 - 한 줄로 컴팩트하게 수정
        st.markdown("""
        <div class="description-box">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                <div style="flex: 2; min-width: 300px;">
                    <h3>📋 프로그램 설명</h3>
                    <p><strong>학교생활기록부II PDF를 업로드하면 자동으로 성적을 산출합니다.</strong></p>
                    <p style="font-size: 0.85rem; opacity: 0.8;">이 프로그램은 학생성적을 분석만 하고 저장은 하지 않습니다.</p>
                </div>
                <div style="flex: 1; min-width: 200px; text-align: right;">
                    <h4>📊 산출내용</h4>
                    <div style="font-size: 0.85rem; line-height: 1.3;">
                        <p>🎯 <strong>2025기준</strong> - 일반12 + 진로3</p>
                        <p>🎯 <strong>2026기준</strong> - 일반10 + 진로5</p>
                        <p>📚 <strong>전과목</strong> - 석차등급 있는 모든 과목</p>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # 파일 업로드 섹션 - 컴팩트하게 수정
        st.markdown('<div class="upload-section">', unsafe_allow_html=True)
        st.markdown("### 📁 PDF 파일 업로드")
        uploaded_file = st.file_uploader(
            "학교생활기록부II PDF 파일을 선택하세요",
            type=['pdf'],
            help="PDF 파일을 드래그하거나 클릭하여 업로드하세요"
        )
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        # 분석 완료 후에는 새 분석을 위한 버튼만 표시
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🔄 새로운 분석 시작", use_container_width=True):
                # 세션 상태 초기화
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
        uploaded_file = None
    
    if uploaded_file is not None:
        # 업로드 상태와 분석 버튼을 한 줄에 배치
        col1, col2 = st.columns([2, 1])
        with col1:
            st.success(f"✅ 업로드 완료: {uploaded_file.name}")
        with col2:
            analyze_button = st.button("🚀 성적 분석 시작", type="primary", use_container_width=True)
        
        if analyze_button:
            # 진행상황 표시
            st.markdown('<div class="progress-container">', unsafe_allow_html=True)
            st.markdown("### 📊 분석 진행상황")
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # PDF에서 성적 추출
            df = extract_grades_from_pdf(uploaded_file, progress_bar, status_text)
            
            st.markdown('</div>', unsafe_allow_html=True)
            
            if df is not None and not df.empty:
                # 세션 상태에 데이터 저장
                st.session_state.df = df
                
                # 성적 계산
                with st.spinner("성적 계산 중..."):
                    # 임시 CSV 파일 생성
                    temp_csv = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv', encoding='utf-8-sig')
                    df.to_csv(temp_csv.name, index=False, encoding='utf-8-sig')
                    
                    # 성적 계산기 실행
                    calculator = GradeCalculator(temp_csv.name)
                    calculator.calculate_all_subjects_gpa()
                    calculator.calculate_2025_2026_gpa()
                    
                    # 세션 상태에 결과 저장
                    st.session_state.calculator = calculator
                    st.session_state.analysis_complete = True
                    
                    # 임시 파일 삭제
                    os.unlink(temp_csv.name)
                
                st.success("🎉 분석 완료!")
                st.rerun()
    
    # 분석 결과 표시 - 분석 완료 시 바로 탭 표시 (구분선 제거)
    if hasattr(st.session_state, 'analysis_complete') and st.session_state.analysis_complete:
        
        # 탭 생성
        tab1, tab2, tab3 = st.tabs(["📊 성적분석결과", "📈 교과분석내용", "💾 다운로드"])
        
        calculator = st.session_state.calculator
        df = st.session_state.df
        
        with tab1:
            st.markdown("## 📊 성적분석결과")
            
            # 결과 카드들
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("""
                <div class="result-card">
                    <h3>📚 전과목</h3>
                    <h2>{}</h2>
                    <p>{}개 과목 | {}학점</p>
                </div>
                """.format(
                    calculator.results['all_subjects']['gpa'],
                    calculator.results['all_subjects']['subject_count'],
                    calculator.results['all_subjects']['total_credits']
                ), unsafe_allow_html=True)
            
            with col2:
                st.markdown("""
                <div class="result-card">
                    <h3>🎯 2025기준</h3>
                    <h2>{}</h2>
                    <p>{}개 과목 | {}학점</p>
                </div>
                """.format(
                    calculator.results['2025']['gpa'],
                    calculator.results['2025']['total_subjects'],
                    calculator.results['2025']['total_credits']
                ), unsafe_allow_html=True)
            
            with col3:
                st.markdown("""
                <div class="result-card">
                    <h3>🎯 2026기준</h3>
                    <h2>{}</h2>
                    <p>{}개 과목 | {}학점</p>
                </div>
                """.format(
                    calculator.results['2026']['gpa'],
                    calculator.results['2026']['total_subjects'],
                    calculator.results['2026']['total_credits']
                ), unsafe_allow_html=True)
            
            # 비교 결과
            st.markdown("### 📈 비교 결과")
            comparison = calculator.results['comparison']
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("2025기준", f"{comparison['2025산출값']}")
            with col2:
                st.metric("2026기준", f"{comparison['2026산출값']}")
            with col3:
                st.metric("결과", comparison['비교'])
        
        with tab2:
            st.markdown("## 📈 교과분석내용")
            
            # 합친 데이터프레임 생성
            combined_df = calculator.create_combined_dataframe()
            
            if not combined_df.empty:
                # 통계 정보
                col1, col2 = st.columns(2)
                with col1:
                    count_2025 = len(combined_df[combined_df['2025기준'] == 'O'])
                    st.metric("2025기준 선택과목", f"{count_2025}개")
                
                with col2:
                    count_2026 = len(combined_df[combined_df['2026기준'] == 'O'])
                    st.metric("2026기준 선택과목", f"{count_2026}개")
                
                # 데이터 표시를 위한 스타일링
                def highlight_rows(row):
                    styles = [''] * len(row)
                    
                    # 2025기준 체크 표시
                    if row['2025기준'] == 'O':
                        for i in range(len(styles)):
                            if i == combined_df.columns.get_loc('2025기준'):
                                styles[i] = 'background-color: #e3f2fd; font-weight: bold;'
                    
                    # 2026기준 체크 표시
                    if row['2026기준'] == 'O':
                        for i in range(len(styles)):
                            if i == combined_df.columns.get_loc('2026기준'):
                                styles[i] = 'background-color: #fce4ec; font-weight: bold;'
                    
                    return styles
                
                # 표 표시
                st.markdown("### 📋 선택과목 상세내역")
                styled_df = combined_df.style.apply(highlight_rows, axis=1)
                st.dataframe(styled_df, use_container_width=True)
            
        with tab3:
            st.markdown("## 💾 다운로드")
            
            # 다운로드 버튼들
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 📊 추출 데이터")
                
                # 1. 전체 추출 과목
                if st.download_button(
                    label="📥 추출과목_전과목",
                    data=df.to_csv(index=False, encoding='utf-8-sig'),
                    file_name=f"추출과목_전과목_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                ):
                    st.success("전과목 데이터 다운로드 완료!")
                
                # 2. 전과목 성적 계산 과목
                all_subjects_df = calculator.results['all_subjects']['subjects']
                if st.download_button(
                    label="📥 전과목성적_계산과목",
                    data=all_subjects_df.to_csv(index=False, encoding='utf-8-sig'),
                    file_name=f"전과목성적_계산과목_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                ):
                    st.success("전과목 성적 데이터 다운로드 완료!")
            
            with col2:
                st.markdown("### 📈 분석 결과")
                
                # 3. 2025/2026 기준 과목
                combined_df = calculator.create_combined_dataframe()
                if not combined_df.empty:
                    if st.download_button(
                        label="📥 25,26기준 교과 추출과목",
                        data=combined_df.to_csv(index=False, encoding='utf-8-sig'),
                        file_name=f"25_26기준_교과_추출과목_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    ):
                        st.success("2025/2026 기준 데이터 다운로드 완료!")
                
                # 4. 성적 계산 방법
                calculation_text = f"""=== 성적 계산 방법 ===

【전과목 계산】
{calculator.results['all_subjects']['calculation_method']}
결과: {calculator.results['all_subjects']['gpa']}

【2025기준 계산】
{calculator.results['2025']['calculation_method']}
결과: {calculator.results['2025']['gpa']}

【2026기준 계산】
{calculator.results['2026']['calculation_method']}
결과: {calculator.results['2026']['gpa']}

【비교 결과】
2025기준: {calculator.results['comparison']['2025산출값']}
2026기준: {calculator.results['comparison']['2026산출값']}
비교: {calculator.results['comparison']['비교']}
"""
                
                if st.download_button(
                    label="📥 성적계산방법",
                    data=calculation_text,
                    file_name=f"성적계산방법_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                    mime="text/plain"
                ):
                    st.success("계산 방법 텍스트 다운로드 완료!")
    
    # 푸터 - 컴팩트하게 수정
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: var(--text-color, #666); padding: 0.5rem; font-size: 0.85rem;">
        <p style="margin: 0.2rem 0;">🎓 대진대학교 학교생활기록부II 자동산출프로그램 | 개인정보 저장 안함</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()