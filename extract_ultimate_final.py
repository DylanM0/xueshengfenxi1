import pdfplumber
import pandas as pd
import re

def extract_ultimate_final_grades(pdf_path):
    """
    PDF에서 모든 성적 테이블을 궁극적으로 완벽하게 추출
    """
    all_subjects = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            print(f"페이지 {page_num} 처리 중...")
            
            tables = page.extract_tables()
            
            for table_idx, table in enumerate(tables):
                if not table or len(table) == 0:
                    continue
                
                subjects = process_ultimate_table(table, page_num, table_idx + 1)
                if subjects:
                    print(f"  - 테이블 {table_idx + 1}: {len(subjects)}개 과목 발견!")
                    all_subjects.extend(subjects)
    
    return all_subjects



def process_ultimate_table(table, page_num, table_idx):
    """
    테이블을 궁극적으로 완벽하게 처리
    """
    if not table or len(table) < 2:
        return []
    
    # 헤더 찾기
    header_info = find_ultimate_header(table)
    if not header_info:
        return []
    
    header_row_idx = header_info['idx']
    table_type = header_info['type']
    header = table[header_row_idx]
    
    # 분류 결정
    classification = determine_ultimate_classification(table_type, header)
    
    print(f"    테이블 유형: {table_type}, 분류: {classification}")
    
    # 데이터 처리
    subjects = []
    
    for row in table[header_row_idx + 1:]:
        if not row:
            continue
        
        # 요약 행 건너뛰기
        if is_ultimate_summary_row(row):
            continue
        
        # 첫 번째 셀이 학기 정보인지 확인
        first_cell = str(row[0]).strip() if row[0] else ''
        if not first_cell.isdigit():
            continue
        
        # 올바른 멀티라인 처리
        subject_rows = process_ultimate_multiline(row, header, table_type)
        
        for subject_data in subject_rows:
            if subject_data.get('과목', '').strip():
                subject_data.update({
                    '페이지': page_num,
                    '테이블번호': table_idx,
                    '테이블유형': table_type,
                    '분류': classification
                })
                subjects.append(subject_data)
    
    return subjects

def find_ultimate_header(table):
    """
    궁극적 헤더 찾기
    """
    for i, row in enumerate(table):
        if not row:
            continue
        
        row_text = ' '.join([str(cell).lower() if cell else '' for cell in row])
        
        # 성적 테이블 헤더 확인
        if ('학기' in row_text and '교과' in row_text and '과목' in row_text):
            if '분포' in row_text:
                return {'idx': i, 'type': 'elective_grades'}
            elif '학점' not in row_text and '점수' not in row_text:
                return {'idx': i, 'type': 'arts_sports'}
            else:
                return {'idx': i, 'type': 'main_grades'}
    
    return None

def determine_ultimate_classification(table_type, header):
    """
    궁극적 분류 결정
    """
    header_text = ' '.join([str(cell).lower() if cell else '' for cell in header])
    
    if '분포' in header_text:
        return '진로'
    elif '체육' in header_text or '예술' in header_text or table_type == 'arts_sports':
        return '예체능'
    else:
        return '일반'

def is_ultimate_summary_row(row):
    """
    궁극적 요약 행 판단
    """
    row_text = ' '.join([str(cell) for cell in row if cell])
    summary_keywords = ['합계', '이수학점', '체육ᆞ예술', '진로 선택', '학년']
    return any(keyword in row_text for keyword in summary_keywords)

def process_ultimate_multiline(row, header, table_type):
    """
    궁극적 멀티라인 처리 - 학점수 기준으로 과목 수 파악
    """
    # 각 셀을 줄바꿈으로 분리
    split_cells = []
    max_lines = 1
    
    for cell in row:
        if cell and '\n' in str(cell):
            lines = [line.strip() for line in str(cell).split('\n') if line.strip()]
            split_cells.append(lines)
            max_lines = max(max_lines, len(lines))
        else:
            split_cells.append([str(cell) if cell else ''])
    
    # 학점수 컬럼(인덱스 3)을 기준으로 과목 수 파악
    credit_lines = split_cells[3] if len(split_cells) > 3 else ['']
    num_subjects = len([line for line in credit_lines if line.strip() and line.strip().replace('.', '').isdigit()])
    
    print(f"      학점수 기준 과목 수: {num_subjects}개")
    
    subjects = []
    seen_subjects = set()
    
    # 교과 컬럼(인덱스 1)과 과목 컬럼(인덱스 2)의 라인 수 확인
    subject_area_lines = split_cells[1] if len(split_cells) > 1 else ['']
    subject_name_lines = split_cells[2] if len(split_cells) > 2 else ['']
    
    # 디버깅: 교과와 과목 라인 출력 (1학년만)
    if '통합과학' in str(subject_name_lines) or '과학탐구실험' in str(subject_name_lines):
        print(f"        교과 라인: {subject_area_lines}")
        print(f"        과목 라인: {subject_name_lines}")
    
    # 과목명 합치기 처리 (줄바꿈으로 분리된 과목명 복원)
    merged_subject_names = merge_split_subject_names(subject_name_lines, credit_lines)
    
    # 학점수가 있는 만큼 과목 처리
    for i in range(num_subjects):
        # 교과와 과목을 정확히 매칭
        subject_area = subject_area_lines[i] if i < len(subject_area_lines) else subject_area_lines[0] if subject_area_lines else ''
        subject_name = merged_subject_names[i] if i < len(merged_subject_names) else subject_name_lines[i] if i < len(subject_name_lines) else ''
        
        # 교과명이 이상한 경우 과목명으로 교과 추정
        if not subject_area.strip() or len(subject_area) < 2 or any(char in subject_area for char in ['포함)', '양', '덕포함']):
            subject_area = classify_by_subject_name(subject_name)
            print(f"        과목 {i+1}: 교과 수정 '{subject_area}' ← 과목명 '{subject_name}'")
        
        # 1학년 과학 과목과 기술가정 과목 디버깅 출력 (간소화)
        if subject_name in ['통합과학', '과학탐구실험', '기술·가정']:
            print(f"        과목 {i+1}: 교과='{subject_area}', 과목='{subject_name}'")
        
        # 빈 과목명은 건너뛰기
        if not subject_name.strip():
            print(f"        과목 {i+1}: 빈 과목명으로 건너뛰기")
            continue
        
        # 과목별로 개별 데이터 생성
        subject = create_ultimate_subject_with_matching(split_cells, header, i, table_type, subject_area, subject_name)
        if subject and subject.get('과목', '').strip():
            subject_key = (subject.get('학기', ''), subject.get('교과', ''), subject.get('과목', ''))
            if subject_key not in seen_subjects:
                seen_subjects.add(subject_key)
                subjects.append(subject)
                # 1학년 과학 과목과 기술가정 과목 디버깅 출력
                if subject.get('과목', '') in ['통합과학', '과학탐구실험', '기술·가정']:
                    print(f"        과목 {i+1}: 추가됨 - {subject.get('과목', '')} ({subject.get('교과', '')}) 석차등급={subject.get('석차등급', '')}")
            else:
                if subject.get('과목', '') in ['통합과학', '과학탐구실험', '기술·가정']:
                    print(f"        과목 {i+1}: 중복으로 건너뛰기 - {subject.get('과목', '')}")
    
    return subjects

def merge_split_subject_names(subject_names, credit_lines):
    """
    줄바꿈으로 분리된 과목명을 학점수를 기준으로 합치기
    """
    if len(subject_names) <= len(credit_lines):
        return subject_names
    
    merged = []
    i = 0
    credit_idx = 0
    
    while i < len(subject_names) and credit_idx < len(credit_lines):
        current_subject = subject_names[i]
        
        # 현재 과목명이 너무 짧고 (2글자 이하) 다음 과목명이 있으면 합치기
        if (len(current_subject.strip()) <= 2 and 
            i + 1 < len(subject_names) and 
            len(subject_names[i + 1].strip()) >= 2):
            
            # 다음 과목명과 합치기
            merged_name = current_subject.strip() + ' ' + subject_names[i + 1].strip()
            merged.append(merged_name)
            print(f"        과목명 합치기: '{current_subject}' + '{subject_names[i + 1]}' → '{merged_name}'")
            i += 2  # 두 개를 합쳤으므로 2칸 이동
        else:
            merged.append(current_subject)
            i += 1
        
        credit_idx += 1
    
    return merged

def create_ultimate_subject_with_matching(split_cells, header, line_idx, table_type, subject_area, subject_name):
    """
    교과-과목 매칭을 통한 과목 데이터 생성 - 9개 교과범위 기준
    """
    subject = {}
    
    # 교과명이 비어있거나 이상한 경우 과목명으로 교과 추정
    if not subject_area.strip() or len(subject_area) < 2:
        subject_area = classify_by_subject_name(subject_name)
    
    for j, cell_lines in enumerate(split_cells):
        if j >= len(header):
            break
        
        # 교과와 과목은 매칭된 값 사용
        if j == 1:  # 교과
            value = subject_area
        elif j == 2:  # 과목
            value = subject_name
        else:
            # 석차등급 컬럼의 경우 특별 처리 (과학탐구실험으로 인한 인덱스 밀림 해결)
            if j == 6 and '등급' in str(header[j]).lower():
                # 과학탐구실험은 석차등급이 없으므로 빈 값
                if subject_name == '과학탐구실험':
                    value = ''
                else:
                    # 석차등급이 있는 과목들만 카운트하여 인덱스 계산
                    grade_idx = calculate_grade_index(split_cells, line_idx)
                    if grade_idx < len(cell_lines):
                        value = cell_lines[grade_idx]
                    else:
                        value = cell_lines[0] if cell_lines else ''
            else:
                # 나머지 값들은 기존 로직 사용
                if line_idx < len(cell_lines):
                    value = cell_lines[line_idx]
                else:
                    value = cell_lines[0] if cell_lines else ''
        
        # 헤더 인덱스에 따른 정확한 매핑
        if j == 0:  # 학기
            subject['학기'] = value
        elif j == 1:  # 교과
            subject['교과'] = standardize_ultimate_subject_area(value)
        elif j == 2:  # 과목
            subject['과목'] = value
        elif j == 3:  # 학점수
            subject['학점수'] = value
        elif j == 4:  # 원점수/평균 또는 성취도
            header_name = str(header[j]).lower() if header[j] else ''
            if '원점수' in header_name or '점수' in header_name:
                subject['원점수_평균'] = value
            elif '성취도' in header_name and '분포' not in header_name:
                subject['성취도'] = value
            else:
                subject['원점수_평균'] = value
        elif j == 5:  # 성취도 또는 석차등급
            header_name = str(header[j]).lower() if header[j] else ''
            if '성취도' in header_name and '분포' not in header_name:
                subject['성취도'] = value
            elif '등급' in header_name:
                # 과학탐구실험은 석차등급 없음
                if subject_name == '과학탐구실험':
                    subject['석차등급'] = ''
                else:
                    subject['석차등급'] = value
            else:
                subject['성취도'] = value
        elif j == 6:  # 석차등급 또는 성취도별분포비율
            header_name = str(header[j]).lower() if header[j] else ''
            if '등급' in header_name:
                # 과학탐구실험은 석차등급 없음
                if subject_name == '과학탐구실험':
                    subject['석차등급'] = ''
                else:
                    subject['석차등급'] = value
                    # 기술·가정 과목 디버깅
                    if subject_name == '기술·가정':
                        print(f"          기술·가정 석차등급 추출: '{value}' (컬럼 {j}, 헤더: {header_name})")
            elif '분포' in header_name:
                subject['성취도별분포비율'] = value
            else:
                # 과학탐구실험은 석차등급 없음
                if subject_name == '과학탐구실험':
                    subject['석차등급'] = ''
                else:
                    subject['석차등급'] = value
                    # 기술·가정 과목 디버깅
                    if subject_name == '기술·가정':
                        print(f"          기술·가정 석차등급 추출: '{value}' (컬럼 {j}, 헤더: {header_name})")
        elif j == 7:  # 비고 또는 성취도별분포비율
            header_name = str(header[j]).lower() if header[j] else ''
            if '비고' in header_name:
                subject['비고'] = value
            elif '분포' in header_name:
                subject['성취도별분포비율'] = value
            else:
                subject['비고'] = value
    
    # 필수 필드 확인
    if not subject.get('과목', '').strip():
        return None
    
    return subject

def calculate_grade_index(split_cells, line_idx):
    """
    석차등급이 있는 과목들만 카운트하여 올바른 인덱스 계산
    과학탐구실험은 석차등급이 없으므로 제외
    """
    # 과목 리스트 가져오기
    subject_names = split_cells[2] if len(split_cells) > 2 else []
    
    # 현재 과목까지 석차등급이 있는 과목 수 카운트
    grade_count = 0
    for i in range(line_idx + 1):
        if i < len(subject_names):
            current_subject = subject_names[i]
            # 과학탐구실험은 석차등급이 없으므로 제외
            if current_subject != '과학탐구실험':
                if i == line_idx:
                    return grade_count
                grade_count += 1
    
    return line_idx  # 기본값

def create_ultimate_subject(split_cells, header, line_idx, table_type):
    """
    궁극적 과목 데이터 생성
    """
    subject = {}
    
    for j, cell_lines in enumerate(split_cells):
        if j >= len(header):
            break
        
        # 값 추출
        if line_idx < len(cell_lines):
            value = cell_lines[line_idx]
        else:
            value = cell_lines[0] if cell_lines else ''
        
        # 헤더 인덱스에 따른 정확한 매핑
        if j == 0:  # 학기
            subject['학기'] = value
        elif j == 1:  # 교과
            subject['교과'] = standardize_ultimate_subject_area(value)
        elif j == 2:  # 과목
            subject['과목'] = value
        elif j == 3:  # 학점수
            subject['학점수'] = value
        elif j == 4:  # 원점수/평균 또는 성취도
            header_name = str(header[j]).lower() if header[j] else ''
            if '원점수' in header_name or '점수' in header_name:
                subject['원점수_평균'] = value
            elif '성취도' in header_name and '분포' not in header_name:
                subject['성취도'] = value
            else:
                subject['원점수_평균'] = value
        elif j == 5:  # 성취도 또는 석차등급
            header_name = str(header[j]).lower() if header[j] else ''
            if '성취도' in header_name and '분포' not in header_name:
                subject['성취도'] = value
            elif '등급' in header_name:
                subject['석차등급'] = value
            else:
                subject['성취도'] = value
        elif j == 6:  # 석차등급 또는 성취도별분포비율
            header_name = str(header[j]).lower() if header[j] else ''
            if '등급' in header_name:
                subject['석차등급'] = value
            elif '분포' in header_name:
                subject['성취도별분포비율'] = value
            else:
                subject['석차등급'] = value
        elif j == 7:  # 비고 또는 성취도별분포비율
            header_name = str(header[j]).lower() if header[j] else ''
            if '비고' in header_name:
                subject['비고'] = value
            elif '분포' in header_name:
                subject['성취도별분포비율'] = value
            else:
                subject['비고'] = value
    
    # 필수 필드 확인
    if not subject.get('과목', '').strip():
        return None
    
    return subject

def standardize_ultimate_subject_area(subject_area):
    """
    궁극적 교과명 표준화 - 9개 교과범위 기준
    """
    if not subject_area:
        return ''
    
    subject_area = str(subject_area).strip()
    
    # 9개 표준 교과로 매핑
    if '국어' in subject_area:
        return '국어'
    elif '영어' in subject_area:
        return '영어'
    elif '수학' in subject_area:
        return '수학'
    elif '한국사' in subject_area:
        return '한국사'
    elif any(keyword in subject_area for keyword in ['사회', '역사', '도덕']):
        return '사회(역사/도덕포함)'
    elif '과학' in subject_area:
        return '과학'
    elif any(keyword in subject_area for keyword in ['기술', '가정', '외국어', '한문', '교양']):
        return '기술・가정/제2외국어/한문/교양'
    elif '체육' in subject_area:
        return '체육'
    elif any(keyword in subject_area for keyword in ['예술', '음악', '미술']):
        return '예술'
    else:
        # 과목명을 기준으로 교과 추정
        return classify_by_subject_name(subject_area)

def classify_by_subject_name(subject_name):
    """
    과목명을 기준으로 교과 분류
    """
    subject_name = str(subject_name).strip()
    
    # 제2외국어 우선 처리 (일본어, 중국어 등)
    if any(keyword in subject_name for keyword in ['일본어', '중국어', '독일어', '프랑스어', '스페인어', '러시아어', '아랍어']):
        return '기술・가정/제2외국어/한문/교양'
    
    # 국어 관련 (제2외국어 제외 후)
    elif any(keyword in subject_name for keyword in ['국어', '문학', '화법', '작문', '독서', '언어']):
        return '국어'
    
    # 영어 관련
    elif any(keyword in subject_name for keyword in ['영어', 'English']):
        return '영어'
    
    # 수학 관련
    elif any(keyword in subject_name for keyword in ['수학', '미적분', '확률', '통계', '기하']):
        return '수학'
    
    # 한국사
    elif '한국사' in subject_name:
        return '한국사'
    
    # 사회 관련
    elif any(keyword in subject_name for keyword in ['사회', '역사', '도덕', '윤리', '정치', '경제', '지리', '법']):
        return '사회(역사/도덕포함)'
    
    # 과학 관련
    elif any(keyword in subject_name for keyword in ['과학', '물리', '화학', '생물', '지구']):
        return '과학'
    
    # 기술가정/제2외국어/한문/교양
    elif any(keyword in subject_name for keyword in ['기술', '가정', '정보', '컴퓨터', '한문', '철학', '논리', '심리', '교육']):
        return '기술・가정/제2외국어/한문/교양'
    
    # 체육
    elif any(keyword in subject_name for keyword in ['체육', '운동', '스포츠']):
        return '체육'
    
    # 예술
    elif any(keyword in subject_name for keyword in ['음악', '미술', '예술']):
        return '예술'
    
    else:
        # 알 수 없는 경우 기타로 분류하되, 너무 이상한 경우 필터링
        if len(subject_name) > 15 or any(char in subject_name for char in ['포함', '양', '덕포함']):
            return '기타'
        return subject_name

def assign_grades_by_classification_pattern(df):
    """
    분류 패턴 기반 학년 할당: 일반-진로-예체능 순서
    """
    df = df.copy()
    
    # 페이지 순서대로 정렬
    df = df.sort_values(['페이지', '테이블번호']).reset_index(drop=True)
    
    current_grade = 1
    last_classification = None
    
    print(f"  학년 분류 시작: 1학년")
    
    for idx, row in df.iterrows():
        classification = row['분류']
        
        # 새로운 일반이 발견되면 학년 증가 (예체능 다음에 오는 경우)
        if classification == '일반' and last_classification == '예체능':
            current_grade += 1
            print(f"  새로운 학년 시작: {current_grade}학년 (예체능 → 일반, 행 {idx+1})")
        
        # 학년 할당
        df.loc[idx, '학년'] = current_grade
        
        # 디버깅: 처음 몇 개와 분류 변경 지점 출력
        if idx < 5 or last_classification != classification:
            print(f"    행 {idx+1}: {classification} → {current_grade}학년")
        
        last_classification = classification
    
    return df

def fix_grade1_science_subjects(df):
    """
    1학년 과학 교과 수정
    """
    df = df.copy()
    
    # 1학년 과학 교과 수정
    for idx, row in df.iterrows():
        if row['학년'] == 1:
            # 기술·가정 과목은 기술・가정/제2외국어/한문/교양 교과로 변경
            if row['과목'] == '기술·가정':
                df.loc[idx, '교과'] = '기술・가정/제2외국어/한문/교양'
                print(f"  1학년 {row['학기']}학기: 기술·가정 → 기술・가정/제2외국어/한문/교양 교과로 수정")
                

            
            # 과학탐구실험의 석차등급 제거 (혹시 남아있다면)
            elif row['과목'] == '과학탐구실험':
                df.loc[idx, '석차등급'] = ''
                print(f"  1학년 {row['학기']}학기: 과학탐구실험 석차등급 제거")
    

    
    return df

def fix_subject_classification_errors(df):
    """
    교과 분류 오류 수정
    """
    df = df.copy()
    
    for idx, row in df.iterrows():
        subject_name = str(row['과목']).strip()
        current_subject_area = str(row['교과']).strip()
        
        # 일본어, 중국어 등 제2외국어는 기술・가정/제2외국어/한문/교양 교과
        if any(keyword in subject_name for keyword in ['일본어', '중국어', '독일어', '프랑스어', '스페인어', '러시아어', '아랍어']):
            if current_subject_area != '기술・가정/제2외국어/한문/교양':
                df.loc[idx, '교과'] = '기술・가정/제2외국어/한문/교양'
                print(f"  교과 수정: {subject_name} → 기술・가정/제2외국어/한문/교양")
        
        # 정보 과목도 기술・가정/제2외국어/한문/교양 교과
        elif '정보' in subject_name:
            if current_subject_area != '기술・가정/제2외국어/한문/교양':
                df.loc[idx, '교과'] = '기술・가정/제2외국어/한문/교양'
                print(f"  교과 수정: {subject_name} → 기술・가정/제2외국어/한문/교양")
        
        # 일본 문화 등 문화 관련 과목도 기술・가정/제2외국어/한문/교양 교과
        elif '문화' in subject_name and any(keyword in subject_name for keyword in ['일본', '중국', '독일', '프랑스']):
            if current_subject_area != '기술・가정/제2외국어/한문/교양':
                df.loc[idx, '교과'] = '기술・가정/제2외국어/한문/교양'
                print(f"  교과 수정: {subject_name} → 기술・가정/제2외국어/한문/교양")
        
        # 잘못 합쳐진 과목명 수정
        elif subject_name == 'Ⅰ 여행지리':
            df.loc[idx, '과목'] = '여행지리'
            print(f"  과목명 수정: 'Ⅰ 여행지리' → '여행지리'")
        
        # 스포츠 생활은 체육 교과
        elif subject_name == '스포츠 생활':
            if current_subject_area != '체육':
                df.loc[idx, '교과'] = '체육'
                print(f"  교과 수정: {subject_name} → 체육")
        
        # 심화 영어 독해는 심화 영어 독해Ⅰ로 수정
        elif subject_name == '심화 영어 독해':
            df.loc[idx, '과목'] = '심화 영어 독해Ⅰ'
            print(f"  과목명 수정: '심화 영어 독해' → '심화 영어 독해Ⅰ'")
    
    return df



def assign_ultimate_classification(df):
    """
    궁극적 분류 재조정 - 성취도별분포비율이 최우선
    """
    df = df.copy()
    
    for idx, row in df.iterrows():
        # 교과명 기반 분류 재조정
        subject_area = str(row['교과'])
        classification = row['분류']
        
        # 최우선: 성취도별분포비율이 있으면 무조건 진로 (교과 상관없이)
        if pd.notna(row.get('성취도별분포비율', '')) and str(row.get('성취도별분포비율', '')).strip():
            df.loc[idx, '분류'] = '진로'
        # 체육, 예술은 예체능 (단, 성취도별분포비율이 없는 경우만)
        elif '체육' in subject_area or '예술' in subject_area:
            df.loc[idx, '분류'] = '예체능'
        # 나머지는 일반 (기존 분류가 진로인 경우는 유지)
        elif classification != '진로':
            df.loc[idx, '분류'] = '일반'
    
    return df

def main():
    pdf_path = "pdf/202대진.pdf"
    
    print("PDF에서 모든 성적 데이터 궁극적 완벽 추출 시작...")
    all_subjects = extract_ultimate_final_grades(pdf_path)
    
    if all_subjects:
        print(f"\n총 {len(all_subjects)}개의 과목을 찾았습니다!")
        
        # DataFrame 생성
        df = pd.DataFrame(all_subjects)
        
        # 분류 재조정 (먼저 올바른 분류 설정)
        df = assign_ultimate_classification(df)
        
        # 분류 패턴 기반 학년 할당
        df = assign_grades_by_classification_pattern(df)
        
        # 1학년 과학 교과 수정
        df = fix_grade1_science_subjects(df)
        
        # 교과 분류 오류 수정
        df = fix_subject_classification_errors(df)
        
        # 중복 제거 전 1학년 과학 과목 확인
        print(f"\n🔍 중복 제거 전 1학년 과학 과목:")
        grade1_science = df[(df['학년'] == 1) & (df['교과'] == '과학')]
        if not grade1_science.empty:
            print(grade1_science[['학년', '학기', '교과', '과목', '학점수']])
        else:
            print("1학년 과학 과목이 없습니다!")
        
        # 중복 제거 (학년, 학기, 교과, 과목 조합 기준으로 변경)
        df = df.drop_duplicates(subset=['학년', '학기', '교과', '과목'], keep='first')
        
        # 이상한 교과명 필터링
        df = df[~df['교과'].isin(['기타', '포함)', '양', '덕포함)'])]
        
        # 컬럼 순서 정리
        priority_cols = ['학년', '학기', '교과', '과목', '학점수', '원점수_평균', '성취도', '석차등급', '성취도별분포비율', '비고', '분류']
        meta_cols = ['페이지', '테이블번호', '테이블유형']
        
        # 존재하는 컬럼만 선택
        final_cols = []
        for col in priority_cols + meta_cols:
            if col in df.columns:
                final_cols.append(col)
        
        # 나머지 컬럼 추가
        for col in sorted(df.columns):
            if col not in final_cols:
                final_cols.append(col)
        
        df = df[final_cols]
        
        # 분류 순서 정의 (일반-진로-예체능)
        classification_order = {'일반': 1, '진로': 2, '예체능': 3}
        df['분류_순서'] = df['분류'].map(classification_order)
        
        # 정렬 (학년, 페이지, 테이블번호 순서로 - 페이지 순서 유지)
        df = df.sort_values(['학년', '페이지', '테이블번호']).reset_index(drop=True)
        
        # 분류_순서 컬럼 제거
        df = df.drop('분류_순서', axis=1)
        
        # 최종 파일 저장
        df.to_csv("ultimate_perfect_grades.csv", index=False, encoding='utf-8-sig')
        print(f"\n🎉 궁극적 완벽 파일 저장됨: ultimate_perfect_grades.csv")
        print(f"총 과목 수: {len(df)}")
        print(f"컬럼: {list(df.columns)}")
        
        # 샘플 데이터 출력
        print(f"\n📋 샘플 데이터:")
        print(df.head(15))
        
        # 상세 통계
        if '학년' in df.columns:
            print(f"\n📊 학년별 과목 수:")
            year_counts = df['학년'].value_counts().sort_index()
            for year, count in year_counts.items():
                if pd.notna(year):
                    print(f"  {year}학년: {count}개")
        
        if '분류' in df.columns:
            print(f"\n📋 분류별 과목 수:")
            class_counts = df['분류'].value_counts()
            for classification, count in class_counts.items():
                print(f"  {classification}: {count}개")
        
        if '교과' in df.columns:
            print(f"\n📚 교과별 과목 수:")
            subject_counts = df['교과'].value_counts()
            for subject_area, count in subject_counts.items():
                print(f"  {subject_area}: {count}개")
        
        # 학년별 분류별 통계
        if '학년' in df.columns and '분류' in df.columns:
            print(f"\n📈 학년별 분류별 과목 수:")
            cross_tab = pd.crosstab(df['학년'], df['분류'], margins=True)
            print(cross_tab)
    else:
        print("성적 테이블을 찾을 수 없습니다.")

if __name__ == "__main__":
    main()