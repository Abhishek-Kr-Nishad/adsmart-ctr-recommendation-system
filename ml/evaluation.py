import numpy as np

class RecommendationEvaluator:
    def __init__(self):
        pass

    @staticmethod
    def precision_at_k(recommended_ids, ground_truth_ids, k):
        """
        Computes Precision@K.
        """
        if not recommended_ids or not ground_truth_ids:
            return 0.0
            
        recommended_k = recommended_ids[:k]
        hits = len(set(recommended_k) & set(ground_truth_ids))
        return hits / float(k)

    @staticmethod
    def recall_at_k(recommended_ids, ground_truth_ids, k):
        """
        Computes Recall@K.
        """
        if not recommended_ids or not ground_truth_ids:
            return 0.0
            
        recommended_k = recommended_ids[:k]
        hits = len(set(recommended_k) & set(ground_truth_ids))
        return hits / float(len(ground_truth_ids))

    @staticmethod
    def ndcg_at_k(recommended_ids, ground_truth_ids, k):
        """
        Computes Normalized Discounted Cumulative Gain (NDCG@K).
        Assumes binary relevance (1 if in ground_truth_ids, else 0).
        """
        if not recommended_ids or not ground_truth_ids:
            return 0.0
            
        recommended_k = recommended_ids[:k]
        dcg = 0.0
        for i, idx in enumerate(recommended_k):
            if idx in ground_truth_ids:
                dcg += 1.0 / np.log2(i + 2) # i+2 because log2(1) is 0, so index is 1-based (i+1)+1
                
        # Calculate Ideal DCG (IDCG)
        idcg = 0.0
        ideal_hits = min(len(ground_truth_ids), k)
        for i in range(ideal_hits):
            idcg += 1.0 / np.log2(i + 2)
            
        if idcg == 0.0:
            return 0.0
            
        return dcg / idcg

    @staticmethod
    def map_at_k(recommended_lists, ground_truth_lists, k):
        """
        Computes Mean Average Precision (MAP@K) over multiple users.
        """
        if len(recommended_lists) != len(ground_truth_lists) or not recommended_lists:
            return 0.0
            
        aps = []
        for recommended_ids, ground_truth_ids in zip(recommended_lists, ground_truth_lists):
            if not recommended_ids or not ground_truth_ids:
                aps.append(0.0)
                continue
                
            ap = 0.0
            hits = 0
            for i, idx in enumerate(recommended_ids[:k]):
                if idx in ground_truth_ids:
                    hits += 1
                    ap += hits / (i + 1)
            
            ideal_hits = min(len(ground_truth_ids), k)
            if ideal_hits > 0:
                ap /= ideal_hits
            else:
                ap = 0.0
            aps.append(ap)
            
        return float(np.mean(aps))

    def evaluate_system(self, recommended_ids, ground_truth_ids, k_list=[5, 10, 20]):
        """
        Computes evaluation report for a single user prediction.
        """
        report = {}
        for k in k_list:
            report[f"precision_at_{k}"] = self.precision_at_k(recommended_ids, ground_truth_ids, k)
            report[f"recall_at_{k}"] = self.recall_at_k(recommended_ids, ground_truth_ids, k)
            report[f"ndcg_at_{k}"] = self.ndcg_at_k(recommended_ids, ground_truth_ids, k)
        return report
