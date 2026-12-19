
from app.services.mastery import generate_knowledge_gap_report

student_ids = [1, 2, 3]

for user_id in student_ids:

    print("\n================================")
    print("STUDENT ID:", user_id)
    print("================================")

    report = generate_knowledge_gap_report(user_id)

    if not report:
        print("No knowledge gaps found.")
    else:
        for topic in report:

            print("\nTopic:", topic["topic_name"])
            print("Mastery Score:", topic["mastery_score"])
            print("Gap Reasons:", topic["gap_reasons"])

            for answer in topic["incorrect_answers"]:
                print("Question:", answer["question"])
                print("Correct Answer:", answer["correct_answer"])
                print("Student Answer:", answer["student_answer"])
