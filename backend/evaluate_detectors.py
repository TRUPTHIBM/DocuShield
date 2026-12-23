
from evaluation_dataset import evaluation_dataset

from app.services.pii_detector import detect_pii
from app.services.llm_detector import detect_pii_llm


def evaluate_detector(detector, detector_name):

    true_positives = 0
    false_positives = 0
    false_negatives = 0

    category_metrics = {}

    print(f"\n{'=' * 55}")
    print(f"EVALUATING: {detector_name}")
    print("=" * 55)

    for case in evaluation_dataset:

        text = case["text"]
        expected = case["annotations"]

        predicted = detector(text)

        # Exact matching using entity type and character positions
        expected_set = {
            (item["entity_type"], item["start"], item["end"])
            for item in expected
        }

        predicted_set = {
            (item["entity_type"], item["start"], item["end"])
            for item in predicted
        }

        matched = expected_set & predicted_set


        # Calculate metrics separately for each PII category.
        all_categories = (
            {item[0] for item in expected_set}
            | {item[0] for item in predicted_set}
        )

        for category in all_categories:
            if category not in category_metrics:
                category_metrics[category] = {
                    "tp": 0,
                    "fp": 0,
                    "fn": 0
                }

            category_expected = {
                item for item in expected_set
                if item[0] == category
            }

            category_predicted = {
                item for item in predicted_set
                if item[0] == category
            }

            category_metrics[category]["tp"] += len(
                category_expected & category_predicted
            )

            category_metrics[category]["fp"] += len(
                category_predicted - category_expected
            )

            category_metrics[category]["fn"] += len(
                category_expected - category_predicted
            )


        case_tp = len(matched)
        case_fp = len(predicted_set - expected_set)
        case_fn = len(expected_set - predicted_set)

        true_positives += case_tp
        false_positives += case_fp
        false_negatives += case_fn

        print(f"\nTest: {case['name']}")
        print(f"Expected: {len(expected_set)}")
        print(f"Predicted: {len(predicted_set)}")
        print(f"Correct: {case_tp}")
        print(f"False Positives: {case_fp}")
        print(f"False Negatives: {case_fn}")


        false_positive_items = predicted_set - expected_set
        false_negative_items = expected_set - predicted_set

        if false_positive_items:
            print("Incorrect detections:")
            for item in sorted(false_positive_items):
                print("  ", item)

        if false_negative_items:
            print("Missed detections:")
            for item in sorted(false_negative_items):
                print("  ", item)



    precision = (
        true_positives / (true_positives + false_positives)
        if true_positives + false_positives else 0
    )

    recall = (
        true_positives / (true_positives + false_negatives)
        if true_positives + false_negatives else 0
    )

    f1_score = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    print("\nCATEGORY-WISE RESULTS")
    print("-" * 75)
    print(
        f"{'Category':<20}"
        f"{'TP':>6}"
        f"{'FP':>6}"
        f"{'FN':>6}"
        f"{'Precision':>12}"
        f"{'Recall':>10}"
        f"{'F1-score':>10}"
    )

    for category, metrics in sorted(category_metrics.items()):

        tp = metrics["tp"]
        fp = metrics["fp"]
        fn = metrics["fn"]

        category_precision = (
            tp / (tp + fp) if tp + fp else 0
        )

        category_recall = (
            tp / (tp + fn) if tp + fn else 0
        )

        category_f1 = (
            2 * category_precision * category_recall
            / (category_precision + category_recall)
            if category_precision + category_recall else 0
        )

        print(
            f"{category:<20}"
            f"{tp:>6}"
            f"{fp:>6}"
            f"{fn:>6}"
            f"{category_precision:>12.4f}"
            f"{category_recall:>10.4f}"
            f"{category_f1:>10.4f}"
        )

    print("\nOVERALL RESULTS")
    print("-" * 35)
    print(f"True Positives: {true_positives}")
    print(f"False Positives: {false_positives}")
    print(f"False Negatives: {false_negatives}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print(f"F1-score: {f1_score:.4f}")

    return {
        "detector": detector_name,
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": precision,
        "recall": recall,
        "f1_score": f1_score
    }


if __name__ == "__main__":

    presidio_results = evaluate_detector(
        detect_pii,
        "Presidio + spaCy"
    )

    llm_results = evaluate_detector(
        detect_pii_llm,
        "Qwen 2.5 3B"
    )
