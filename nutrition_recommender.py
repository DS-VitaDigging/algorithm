from flask import Flask, request, jsonify
import pymysql
import re

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False


DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "vitadigging",
    "charset": "utf8mb4",
    "use_unicode": True,
    "cursorclass": pymysql.cursors.DictCursor
}

# 성분 카테고리 매핑
category_map = {
    '비타민B군': ['비타민B1', '비타민B2', '비타민B6', '비타민B12', '나이아신', '판토텐산', '엽산'],
    '비타민C': ['비타민C'],
    '비타민D': ['비타민D', '비타민D3'],
    '비타민A': ['비타민A', '베타카로틴'],
    '비타민E': ['비타민E'],
    '미네랄': ['아연', '셀레늄', '셀렌', '칼슘', '마그네슘', '구리', '망간', '철', '철분'],
    '오메가3/EPA/DHA': ['EPA 및 DHA 함유 유지', '오메가-3지방산함유유지 제품'],
    '기능성 원료': [
        '홍삼제품', '루테인', '루테인 제품', '프로바이오틱스', '프로바이오틱스 제품',
        '헤마토코쿠스 추출물', 'N-아세틸글루코사민',
        '백수오등 복합추출물', '가르시니아캄보지아 추출물', '디메틸설폰(Methyl sulfonylmethane, MSM) 제품',
        '밀크씨슬(카르두스 마리아누스) 추출물', '그린커피빈추출물',
        '글루코사민 제품', '클로렐라 제품', '홍삼(원료성)', '피브로인효소가수분해물',
        '폴리코사놀-사탕수수 왁스알코올'
    ]
}

def normalize_ingredient(s):
    s = s.lower().replace(" ", "")
    s = re.sub(r'[^가-힣a-z0-9]', '', s)
    return s

def split_ingredients(s):
    return [x.strip() for x in re.split(r'[,\n;/·]', s) if x.strip()]

def group_normalize(ingredient):
    ingredient_clean = normalize_ingredient(ingredient)
    for group, members in category_map.items():
        for m in members:
            if normalize_ingredient(m) == ingredient_clean:
                return group
    return ingredient_clean

def fetch_products():
    connection = pymysql.connect(**DB_CONFIG)
    try:
        with connection.cursor() as cursor:
            sql = "SELECT id, name, category, image_url, manufacturer, ingredients FROM products"
            cursor.execute(sql)
            rows = cursor.fetchall()
            print("Fetched Products:", rows)  # 데이터 확인
            return rows
    finally:
        connection.close()

def recommend_products(user_needs, top_n=5):
    products = fetch_products()
    results = []

    for p in products:
        ingredients_list = split_ingredients(p.get("ingredients", ""))
        # 점수 계산
        product_groups = set(group_normalize(ing) for ing in ingredients_list)
        target_groups = set(group_normalize(t) for t in user_needs)
        score = len(product_groups & target_groups)
        if score > 0:
            results.append(p)
            # results.append({**p, "score": score}) # 점수 출력 관련 코드

    # 점수 기준 내림차순 정렬
    results_sorted = sorted(results, key=lambda x: len(set(group_normalize(ing) for ing in split_ingredients(x.get("ingredients", ""))) & set(group_normalize(t) for t in user_needs)), reverse=True)
    # results_sorted = sorted(results, key=lambda x: x["score"], reverse=True) # 점수 출력 관련 코드
    return results_sorted[:top_n]

# Flask 라우트
@app.route('/recommend', methods=['POST'])
def recommend_api():
    try:
        data = request.get_json(force=True)
        print("Request Data:", data)  # 요청 데이터 로그
        user_needs = data.get("vitamins", [])
        if not user_needs:
            return jsonify({"error": "vitamins 값을 보내주세요"}), 400

        recommended = recommend_products(user_needs)
        simplified = [{
            "id" : p.get("id", ""),
            "name": p.get("name", ""),
            "category": p.get("category", ""),
            "image_url": p.get("image_url", ""),
            "manufacturer": p.get("manufacturer", ""),
            # "score": p.get("score", 0)  # 점수 출력 관련 코드
        } for p in recommended]

        return jsonify({"recommendations": simplified})
    except Exception as e:
        import traceback
        traceback.print_exc()  # 터미널에 전체 에러 출력
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
