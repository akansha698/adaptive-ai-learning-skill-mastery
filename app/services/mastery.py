
from sqlalchemy import text
from app.database import engine


def calculate_mastery(correct_answers, total_attempts):

    if total_attempts <= 0:
        return None

    if correct_answers < 0 or correct_answers > total_attempts:
        raise ValueError("Invalid number of correct answers")

    score = (correct_answers / total_attempts) * 100

    return round(score, 2)


def get_mastery_level(mastery_score):

    if mastery_score is None:
        return "Not Assessed"

    if mastery_score < 40:
        return "Weak"

    elif mastery_score < 60:
        return "Developing"

    elif mastery_score < 80:
        return "Moderate"

    else:
        return "Strong"


def update_topic_mastery(user_id, topic_id):

    # Step 1: Get the student's quiz performance for this topic
    performance_query = text("""
        SELECT
            COUNT(*) AS total_attempts,
            COUNT(*) FILTER (WHERE a.correct = TRUE) AS correct_answers
        FROM attempts a
        JOIN questions q
            ON a.question_id = q.id
        WHERE a.user_id = :user_id
          AND q.topic_id = :topic_id
    """)

    with engine.begin() as connection:

        # Step 2: Execute the query
        result = connection.execute(
            performance_query,
            {
                "user_id": user_id,
                "topic_id": topic_id
            }
        )

        performance = result.mappings().one()

        total = performance["total_attempts"]
        correct = performance["correct_answers"]

        # Step 3: Calculate mastery
        score = calculate_mastery(correct, total)

        # Step 4: If the student has no attempts, don't save a score
        if score is None:
            return {
                "message": "Student has not attempted this topic yet",
                "user_id": user_id,
                "topic_id": topic_id,
                "mastery_score": None,
                "mastery_level": "Not Assessed"
            }

        # Step 5: Insert or update the mastery table
        update_query = text("""
            INSERT INTO mastery
                (user_id, topic_id, mastery_score, updated_at)
            VALUES
                (:user_id, :topic_id, :score, CURRENT_TIMESTAMP)

            ON CONFLICT (user_id, topic_id)
            DO UPDATE SET
                mastery_score = EXCLUDED.mastery_score,
                updated_at = CURRENT_TIMESTAMP
        """)

        connection.execute(
            update_query,
            {
                "user_id": user_id,
                "topic_id": topic_id,
                "score": score
            }
        )

        # Step 6: Return the result
        return {
            "message": "Mastery updated successfully",
            "user_id": user_id,
            "topic_id": topic_id,
            "total_attempts": total,
            "correct_answers": correct,
            "mastery_score": score,
            "mastery_level": get_mastery_level(score)
        }
        
  
def detect_weak_topics(user_id):
    weak_topics_query = text("""
        SELECT
            u.id AS user_id,
            u.name AS student_name,
            t.id AS topic_id,
            t.name AS topic_name,
            m.mastery_score
        FROM mastery m
        JOIN users u
            ON m.user_id = u.id
        JOIN topics t
            ON m.topic_id = t.id
        WHERE m.user_id = :user_id
          AND m.mastery_score < 40
        ORDER BY m.mastery_score ASC
    """)

    with engine.connect() as connection:
        result = connection.execute(
            weak_topics_query,
            {"user_id": user_id}
        )

        weak_topics = result.mappings().all()

    return [dict(topic) for topic in weak_topics]
        
        
 
def analyze_prerequisites(user_id):
    prerequisite_query = text("""
        SELECT
            u.name AS student_name,
            t.id AS topic_id,
            t.name AS topic_to_learn,
            pt.id AS prerequisite_topic_id,
            pt.name AS prerequisite_topic,
            m.mastery_score,
            p.strength
        FROM prerequisites p

        JOIN topics t
            ON p.topic_id = t.id

        JOIN topics pt
            ON p.prerequisite_topic_id = pt.id

        JOIN users u
            ON u.id = :user_id

        LEFT JOIN mastery m
            ON m.topic_id = p.prerequisite_topic_id
            AND m.user_id = u.id

        ORDER BY t.name
    """)

    with engine.connect() as connection:
        result = connection.execute(
            prerequisite_query,
            {"user_id": user_id}
        )

        prerequisites = result.mappings().all()

    analysis = []

    for item in prerequisites:

        score = item["mastery_score"]

        if score is None:
            status = "Not Assessed"

        elif score >= 70:
            status = "Ready"

        else:
            status = "Not Ready"

        analysis.append({
            "student_name": item["student_name"],
            "topic_to_learn": item["topic_to_learn"],
            "prerequisite_topic": item["prerequisite_topic"],
            "prerequisite_mastery": score,
            "strength": item["strength"],
            "status": status
        })

    return analysis
   
def check_topic_readiness(user_id):

    prerequisites = analyze_prerequisites(user_id)

    topic_groups = {}

    # Group prerequisites by the topic to learn
    for item in prerequisites:

        topic_name = item["topic_to_learn"]

        if topic_name not in topic_groups:
            topic_groups[topic_name] = []

        topic_groups[topic_name].append(item)

    readiness_report = []

    # Check all prerequisites of each topic
    for topic_name, required_topics in topic_groups.items():

        scores = [
            item["prerequisite_mastery"]
            for item in required_topics
        ]

        if any(
            score is not None and score < 70
            for score in scores
        ):
            overall_status = "Not Ready"

        elif any(score is None for score in scores):
            overall_status = "Not Assessed"

        else:
            overall_status = "Ready"

        readiness_report.append({
            "topic_to_learn": topic_name,
            "prerequisites": required_topics,
            "overall_status": overall_status
        })

    return readiness_report


    
def detect_knowledge_gaps(user_id):

    gap_query = text("""
        SELECT
            u.id AS user_id,
            u.name AS student_name,
            t.id AS topic_id,
            t.name AS topic_name,
            q.id AS question_id,
            q.question,
            q.answer AS correct_answer,
            a.answer AS student_answer,
            m.mastery_score

        FROM attempts a

        JOIN users u
            ON a.user_id = u.id

        JOIN questions q
            ON a.question_id = q.id

        JOIN topics t
            ON q.topic_id = t.id

        LEFT JOIN mastery m
            ON m.user_id = a.user_id
            AND m.topic_id = q.topic_id

        WHERE a.user_id = :user_id
          AND a.correct = FALSE

        ORDER BY a.id
    """)

    

def detect_knowledge_gaps(user_id):

    gap_query = text("""
        SELECT
            u.id AS user_id,
            u.name AS student_name,
            t.id AS topic_id,
            t.name AS topic_name,
            q.id AS question_id,
            q.question,
            q.answer AS correct_answer,
            a.answer AS student_answer,
            m.mastery_score

        FROM attempts a

        JOIN users u
            ON a.user_id = u.id

        JOIN questions q
            ON a.question_id = q.id

        JOIN topics t
            ON q.topic_id = t.id

        LEFT JOIN mastery m
            ON m.user_id = a.user_id
            AND m.topic_id = q.topic_id

        WHERE a.user_id = :user_id
          AND a.correct = FALSE

        ORDER BY a.id
    """)

    with engine.connect() as connection:

        result = connection.execute(
            gap_query,
            {"user_id": user_id}
        )

        gaps = result.mappings().all()

    return [dict(gap) for gap in gaps]


def generate_knowledge_gap_report(user_id):

    weak_topics = detect_weak_topics(user_id)

    incorrect_answers = detect_knowledge_gaps(user_id)

    report = {}

    # Step 1: Add topics having low mastery
    for topic in weak_topics:

        topic_id = topic["topic_id"]

        report[topic_id] = {
            "student_name": topic["student_name"],
            "topic_name": topic["topic_name"],
            "mastery_score": topic["mastery_score"],
            "incorrect_answers": [],
            "gap_reasons": ["Low mastery score"]
        }

    # Step 2: Add topics having incorrect answers
    for answer in incorrect_answers:

        topic_id = answer["topic_id"]

        if topic_id not in report:

            report[topic_id] = {
                "student_name": answer["student_name"],
                "topic_name": answer["topic_name"],
                "mastery_score": answer["mastery_score"],
                "incorrect_answers": [],
                "gap_reasons": []
            }

        report[topic_id]["incorrect_answers"].append({
            "question": answer["question"],
            "correct_answer": answer["correct_answer"],
            "student_answer": answer["student_answer"]
        })

        if "Incorrect answers" not in report[topic_id]["gap_reasons"]:
            report[topic_id]["gap_reasons"].append("Incorrect answers")

    return list(report.values())



def recommend_learning_topics(user_id):

    recommendation_query = text("""
        SELECT
            t.id AS topic_id,
            t.name AS topic_name,
            t.difficulty,
            m.mastery_score,

            (
                SELECT COUNT(*)
                FROM attempts a
                JOIN questions q
                    ON a.question_id = q.id
                WHERE a.user_id = :user_id
                  AND q.topic_id = t.id
                  AND a.correct = FALSE
            ) AS incorrect_count

        FROM topics t

        LEFT JOIN mastery m
            ON m.topic_id = t.id
            AND m.user_id = :user_id

        WHERE
            (m.mastery_score IS NULL OR m.mastery_score < 80)

            AND NOT EXISTS (
                SELECT 1
                FROM prerequisites p

                LEFT JOIN mastery pm
                    ON pm.topic_id = p.prerequisite_topic_id
                    AND pm.user_id = :user_id

                WHERE p.topic_id = t.id
                  AND (
                      pm.mastery_score IS NULL
                      OR pm.mastery_score < 70
                  )
            )

        ORDER BY
            CASE WHEN m.mastery_score IS NULL THEN 1 ELSE 0 END,
            m.mastery_score ASC,
            incorrect_count DESC,
            t.difficulty ASC
    """)

    with engine.connect() as connection:

        result = connection.execute(
            recommendation_query,
            {"user_id": user_id}
        )

        topics = result.mappings().all()

    recommendations = []

    for topic in topics:

        score = topic["mastery_score"]
        incorrect_count = topic["incorrect_count"]

        if score is None:
            priority = "Next Topic"
            reason = "This topic has not been assessed yet."

        elif score < 40:
            priority = "High"
            reason = "Very low mastery. Revise this topic."

        elif score < 60:
            priority = "Medium"
            reason = "Mastery needs improvement. Practice this topic."

        else:
            priority = "Normal"
            reason = "Strengthen your understanding through practice."

        if incorrect_count > 0:
            reason += f" You also have {incorrect_count} incorrect answer(s)."

        recommendations.append({
            "topic_id": topic["topic_id"],
            "topic_name": topic["topic_name"],
            "mastery_score": score,
            "difficulty": topic["difficulty"],
            "incorrect_count": incorrect_count,
            "priority": priority,
            "reason": reason
        })

    return recommendations

