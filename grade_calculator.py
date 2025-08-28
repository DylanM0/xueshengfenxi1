import pandas as pd
import numpy as np
from datetime import datetime

class GradeCalculator:
    def __init__(self, csv_file_path):
        """성적 계산기 초기화"""
        self.df = pd.read_csv(csv_file_path, encoding='utf-8-sig')
        self.results = {}
        
    def calculate_all_subjects_gpa(self):
        """전과목 성적 계산"""
        print("=== 전과목 성적 계산 ===")
        
        # 1. 석차등급이 1~9까지 숫자가 있는 행만 추출
        # NaN이 아니고 문자열로 변환했을 때 숫자인 것만
        mask = (
            self.df['석차등급'].notna() & 
            self.df['석차등급'].astype(str).str.strip().str.isdigit()
        )
        valid_grades = self.df[mask].copy()
        
        # 석차등급을 정수로 변환하고 1~9 범위 확인
        valid_grades['석차등급'] = pd.to_numeric(valid_grades['석차등급'], errors='coerce')
        valid_grades = valid_grades[
            valid_grades['석차등급'].between(1, 9)
        ].copy()
        
        if valid_grades.empty:
            print("석차등급이 있는 과목이 없습니다.")
            return None
        
        # 학점수를 숫자로 변환
        valid_grades['학점수'] = pd.to_numeric(valid_grades['학점수'], errors='coerce')
        
        # 2. 계산: (학점수*석차등급)의 합 / 학점수의 합
        total_weighted_grade = (valid_grades['학점수'] * valid_grades['석차등급']).sum()
        total_credits = valid_grades['학점수'].sum()
        gpa = total_weighted_grade / total_credits
        
        # 소수점 셋째자리에서 반올림
        gpa_rounded = round(gpa, 2)
        
        result = {
            'subjects': valid_grades,
            'subject_count': len(valid_grades),
            'total_credits': total_credits,
            'gpa': gpa_rounded,
            'calculation_method': "전과목 계산 방법:\n1. 석차등급이 1~9까지 숫자가 있는 행만 추출\n2. (학점수*석차등급)의 합 / 학점수의 합 = 산출값\n3. 소수점 셋째자리에서 반올림"
        }
        
        self.results['all_subjects'] = result
        
        print(f"등급이 있는 과목 수: {len(valid_grades)}개")
        print(f"총 학점수: {total_credits}")
        print(f"전과목 GPA: {gpa_rounded}")
        
        return result
    
    def calculate_2025_2026_gpa(self):
        """2025기준, 2026기준 성적 계산"""
        print("\n=== 2025/2026 기준 성적 계산 ===")
        
        # 학년을 정수형으로 변환
        if '학년' in self.df.columns:
            self.df['학년'] = self.df['학년'].astype(int)
        
        # 1. 3학년 2학기 제외
        filtered_df = self.df[~((self.df['학년'] == 3) & (self.df['학기'] == '2'))].copy()
        
        # 2. 국어, 영어, 수학, 사회, 한국사, 과학 교과만 추출
        target_subjects = ['국어', '영어', '수학', '사회(역사/도덕포함)', '한국사', '과학']
        subject_df = filtered_df[filtered_df['교과'].isin(target_subjects)].copy()
        
        # 일반과 진로 분리
        general_df = subject_df[subject_df['분류'] == '일반'].copy()
        career_df = subject_df[subject_df['분류'] == '진로'].copy()
        
        # 일반 과목 처리
        general_selected = self._select_general_subjects(general_df)
        
        # 진로 과목 처리
        career_selected = self._select_career_subjects(career_df)
        
        # 2025기준 (일반 12과목 + 진로 3과목)
        result_2025 = self._calculate_gpa_by_year(general_selected, career_selected, 2025, 12, 3)
        
        # 2026기준 (일반 10과목 + 진로 5과목)
        result_2026 = self._calculate_gpa_by_year(general_selected, career_selected, 2026, 10, 5)
        
        # 결과 비교
        comparison = self._compare_results(result_2025, result_2026)
        
        self.results['2025'] = result_2025
        self.results['2026'] = result_2026
        self.results['comparison'] = comparison
        
        return result_2025, result_2026, comparison
    
    def _select_general_subjects(self, general_df):
        """일반 과목 선택 (등급이 높은 순, 같으면 학점수 높은 순)"""
        # 석차등급이 있는 과목만
        mask = (
            general_df['석차등급'].notna() & 
            general_df['석차등급'].astype(str).str.strip().str.isdigit()
        )
        valid_general = general_df[mask].copy()
        
        if valid_general.empty:
            return pd.DataFrame()
        
        valid_general['석차등급'] = pd.to_numeric(valid_general['석차등급'], errors='coerce')
        valid_general['학점수'] = pd.to_numeric(valid_general['학점수'], errors='coerce')
        
        # 등급 높은 순(1등급이 높음), 학점수 높은 순으로 정렬
        valid_general = valid_general.sort_values(['석차등급', '학점수'], ascending=[True, False])
        
        return valid_general
    
    def _select_career_subjects(self, career_df):
        """진로 과목 선택 (A=1, B=2, C=4로 변환 후 등급 높은 순)"""
        # 성취도가 있는 과목만
        valid_career = career_df[career_df['성취도'].notna()].copy()
        
        if valid_career.empty:
            return pd.DataFrame()
        
        # A, B, C를 석차등급으로 변환
        def convert_achievement_to_grade(achievement):
            achievement_str = str(achievement).upper()
            if 'A' in achievement_str:
                return 1
            elif 'B' in achievement_str:
                return 2
            elif 'C' in achievement_str:
                return 4
            else:
                return 9  # 기타는 9등급으로
        
        valid_career['진로등급'] = valid_career['성취도'].apply(convert_achievement_to_grade)
        valid_career['학점수'] = pd.to_numeric(valid_career['학점수'], errors='coerce')
        
        # 등급 높은 순, 학점수 높은 순으로 정렬
        valid_career = valid_career.sort_values(['진로등급', '학점수'], ascending=[True, False])
        
        return valid_career
    
    def _calculate_gpa_by_year(self, general_df, career_df, year, general_count, career_count):
        """연도별 GPA 계산"""
        # 상위 과목 선택
        selected_general = general_df.head(general_count) if not general_df.empty else pd.DataFrame()
        selected_career = career_df.head(career_count) if not career_df.empty else pd.DataFrame()
        
        # 결합
        all_selected = []
        
        # 일반 과목 추가
        for _, row in selected_general.iterrows():
            subject_info = {
                '순번': len(all_selected) + 1,
                '학년': row['학년'],
                '학기': row['학기'],
                '교과': row['교과'],
                '과목': row['과목'],
                '학점수': row['학점수'],
                '석차등급': row['석차등급'],
                '성취도': row.get('성취도', ''),
                '진로등급': '',
                f'{year}기준': 'O',
                '분류': '일반'
            }
            all_selected.append(subject_info)
        
        # 진로 과목 추가
        for _, row in selected_career.iterrows():
            subject_info = {
                '순번': len(all_selected) + 1,
                '학년': row['학년'],
                '학기': row['학기'],
                '교과': row['교과'],
                '과목': row['과목'],
                '학점수': row['학점수'],
                '석차등급': row['진로등급'],
                '성취도': row.get('성취도', ''),
                '진로등급': row['진로등급'],
                f'{year}기준': 'O',
                '분류': '진로'
            }
            all_selected.append(subject_info)
        
        # DataFrame 생성
        selected_df = pd.DataFrame(all_selected)
        
        # GPA 계산
        if not selected_df.empty:
            total_weighted = (selected_df['학점수'] * selected_df['석차등급']).sum()
            total_credits = selected_df['학점수'].sum()
            gpa = round(total_weighted / total_credits, 2)
        else:
            gpa = 0.0
            total_credits = 0
        
        return {
            'year': year,
            'subjects': selected_df,
            'general_count': len(selected_general),
            'career_count': len(selected_career),
            'total_subjects': len(selected_df),
            'total_credits': total_credits,
            'gpa': gpa,
            'calculation_method': f"{year}기준 계산 방법:\n1. 3학년 2학기 제외\n2. 국어, 영어, 수학, 사회, 한국사, 과학 교과만 추출\n3. 일반: 등급 높은 순으로 {general_count}과목 선택\n4. 진로: A=1등급, B=2등급, C=4등급으로 변환 후 {career_count}과목 선택\n5. (학점수*석차등급)의 합 / 학점수의 합"
        }
    
    def _compare_results(self, result_2025, result_2026):
        """2025와 2026 결과 비교"""
        gpa_2025 = result_2025['gpa']
        gpa_2026 = result_2026['gpa']
        
        difference = gpa_2026 - gpa_2025
        
        if difference > 0:
            comparison_text = f"2025기준이 {abs(difference):.2f}등급 유리"
        elif difference < 0:
            comparison_text = f"2026기준이 {abs(difference):.2f}등급 유리"
        else:
            comparison_text = "동일"
        
        return {
            '2025산출값': gpa_2025,
            '2026산출값': gpa_2026,
            '비교': comparison_text
        }
    
    def create_combined_dataframe(self):
        """2025, 2026 기준을 합친 DataFrame 생성"""
        if '2025' not in self.results or '2026' not in self.results:
            return pd.DataFrame()
        
        # 모든 선택된 과목 수집
        all_subjects = {}
        
        # 2025 기준 과목들
        for _, row in self.results['2025']['subjects'].iterrows():
            key = (row['학년'], row['학기'], row['교과'], row['과목'])
            if key not in all_subjects:
                all_subjects[key] = {
                    '순번': len(all_subjects) + 1,
                    '학년': row['학년'],
                    '학기': row['학기'],
                    '교과': row['교과'],
                    '과목': row['과목'],
                    '학점수': row['학점수'],
                    '석차등급': row['석차등급'],
                    '성취도': row['성취도'],
                    '진로등급': row['진로등급'],
                    '2025기준': '',
                    '2026기준': ''
                }
            all_subjects[key]['2025기준'] = 'O'
        
        # 2026 기준 과목들
        for _, row in self.results['2026']['subjects'].iterrows():
            key = (row['학년'], row['학기'], row['교과'], row['과목'])
            if key not in all_subjects:
                all_subjects[key] = {
                    '순번': len(all_subjects) + 1,
                    '학년': row['학년'],
                    '학기': row['학기'],
                    '교과': row['교과'],
                    '과목': row['과목'],
                    '학점수': row['학점수'],
                    '석차등급': row['석차등급'],
                    '성취도': row['성취도'],
                    '진로등급': row['진로등급'],
                    '2025기준': '',
                    '2026기준': ''
                }
            all_subjects[key]['2026기준'] = 'O'
        
        # DataFrame 생성
        combined_df = pd.DataFrame(list(all_subjects.values()))
        
        # 순번 재정렬
        combined_df['순번'] = range(1, len(combined_df) + 1)
        
        return combined_df
    
    def save_to_excel(self, filename=None):
        """결과를 엑셀 파일로 저장"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"성적계산결과_{timestamp}.xlsx"
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # 전과목 결과
            if 'all_subjects' in self.results:
                self.results['all_subjects']['subjects'].to_excel(
                    writer, sheet_name='전과목', index=False
                )
            
            # 2025/2026 합친 결과
            combined_df = self.create_combined_dataframe()
            if not combined_df.empty:
                combined_df.to_excel(writer, sheet_name='2025_2026기준', index=False)
            
            # 요약 결과
            summary_data = []
            if 'all_subjects' in self.results:
                summary_data.append({
                    '구분': '전과목',
                    '과목수': self.results['all_subjects']['subject_count'],
                    '총학점': self.results['all_subjects']['total_credits'],
                    'GPA': self.results['all_subjects']['gpa'],
                    '비고': ''
                })
            
            if '2025' in self.results and '2026' in self.results:
                summary_data.extend([
                    {
                        '구분': '2025기준',
                        '과목수': self.results['2025']['total_subjects'],
                        '총학점': self.results['2025']['total_credits'],
                        'GPA': self.results['2025']['gpa'],
                        '비고': f"일반{self.results['2025']['general_count']}+진로{self.results['2025']['career_count']}"
                    },
                    {
                        '구분': '2026기준',
                        '과목수': self.results['2026']['total_subjects'],
                        '총학점': self.results['2026']['total_credits'],
                        'GPA': self.results['2026']['gpa'],
                        '비고': f"일반{self.results['2026']['general_count']}+진로{self.results['2026']['career_count']}"
                    },
                    {
                        '구분': '비교결과',
                        '과목수': '',
                        '총학점': '',
                        'GPA': '',
                        '비고': self.results['comparison']['비교']
                    }
                ])
            
            if summary_data:
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='요약', index=False)
        
        print(f"엑셀 파일 저장 완료: {filename}")
        return filename
    
    def save_calculation_methods(self, filename=None):
        """계산 방법을 텍스트 파일로 저장"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"계산방법_{timestamp}.txt"
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=== 성적 계산 방법 ===\n\n")
            
            if 'all_subjects' in self.results:
                f.write("【전과목 계산】\n")
                f.write(self.results['all_subjects']['calculation_method'])
                f.write(f"\n결과: {self.results['all_subjects']['gpa']}\n\n")
            
            if '2025' in self.results:
                f.write("【2025기준 계산】\n")
                f.write(self.results['2025']['calculation_method'])
                f.write(f"\n결과: {self.results['2025']['gpa']}\n\n")
            
            if '2026' in self.results:
                f.write("【2026기준 계산】\n")
                f.write(self.results['2026']['calculation_method'])
                f.write(f"\n결과: {self.results['2026']['gpa']}\n\n")
            
            if 'comparison' in self.results:
                f.write("【비교 결과】\n")
                f.write(f"2025기준: {self.results['comparison']['2025산출값']}\n")
                f.write(f"2026기준: {self.results['comparison']['2026산출값']}\n")
                f.write(f"비교: {self.results['comparison']['비교']}\n")
        
        print(f"계산 방법 텍스트 파일 저장 완료: {filename}")
        return filename
    
    def print_results(self):
        """결과 출력"""
        print("\n" + "="*50)
        print("성적 계산 결과")
        print("="*50)
        
        if 'all_subjects' in self.results:
            result = self.results['all_subjects']
            print(f"\n【전과목】")
            print(f"등급이 있는 과목 수: {result['subject_count']}개")
            print(f"총 학점수: {result['total_credits']}")
            print(f"GPA: {result['gpa']}")
        
        if '2025' in self.results and '2026' in self.results:
            print(f"\n【2025기준】")
            print(f"선택 과목 수: {self.results['2025']['total_subjects']}개 (일반{self.results['2025']['general_count']}+진로{self.results['2025']['career_count']})")
            print(f"총 학점수: {self.results['2025']['total_credits']}")
            print(f"GPA: {self.results['2025']['gpa']}")
            
            print(f"\n【2026기준】")
            print(f"선택 과목 수: {self.results['2026']['total_subjects']}개 (일반{self.results['2026']['general_count']}+진로{self.results['2026']['career_count']})")
            print(f"총 학점수: {self.results['2026']['total_credits']}")
            print(f"GPA: {self.results['2026']['gpa']}")
            
            print(f"\n【비교】")
            print(f"2025기준: {self.results['comparison']['2025산출값']}")
            print(f"2026기준: {self.results['comparison']['2026산출값']}")
            print(f"결과: {self.results['comparison']['비교']}")

def main():
    # 성적 계산기 실행
    calculator = GradeCalculator("ultimate_perfect_grades.csv")
    
    # 전과목 계산
    calculator.calculate_all_subjects_gpa()
    
    # 2025/2026 기준 계산
    calculator.calculate_2025_2026_gpa()
    
    # 결과 출력
    calculator.print_results()
    
    # 엑셀 파일 저장
    excel_file = calculator.save_to_excel()
    
    # 계산 방법 텍스트 파일 저장
    text_file = calculator.save_calculation_methods()
    
    print(f"\n파일 저장 완료:")
    print(f"- 엑셀: {excel_file}")
    print(f"- 텍스트: {text_file}")

if __name__ == "__main__":
    main()