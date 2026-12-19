
from app.services.mastery import recommend_learning_topics

student_ids = [1, 2, 3]

for user_id in student_ids:

    print("\n===================================")
    print("RECOMMENDATIONS FOR STUDENT:", user_id)
    print("===================================")

    recommendations = recommend_learning_topics(user_id)

    if not recommendations:
        print("No recommendations available.")

    for topic in recommendations:

        print("\nTopic:", topic["topic_name"])
        print("Mastery:", topic["mastery_score"])
        print("Priority:", topic["priority"])
        print("Reason:", topic["reason"])
