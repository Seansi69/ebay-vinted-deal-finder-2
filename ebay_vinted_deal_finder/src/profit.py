def enrich_listing(item, estimate):
    low = float(estimate.get("resale_low", 0) or 0)
    high = float(estimate.get("resale_high", low) or low)
    # Conservative: use low end, and do not invent postage or seller-fee deductions.
    buy = float(item.get("ebay_price") or 0)
    postage = float(item.get("postage") or 0)
    profit = low - buy - postage
    cost = buy + postage
    roi = profit / cost * 100 if cost else 0
    confidence = 20 if estimate.get("evidence_type") == "user_target_assumption" else 55
    condition = str(item.get("condition", "")).lower()
    if "new" in condition: confidence += 10
    score = max(0, min(100, round(max(0, profit) * 0.8 + max(0, roi) * 0.25 + confidence * 0.3)))
    title = str(item.get("title", "")).lower()
    # Lightweight risk heuristic only; this is not authentication.
    risk_terms = ["replica", "fake", "inspired", "not genuine", "copy"]
    authenticity_flag = any(t in title for t in risk_terms) or buy < 2
    return {**item, "resale_estimate": low, "resale_high": high,
            "estimate_label": "Unverified target assumption" if confidence <= 30 else "Manually researched estimate",
            "estimated_profit": profit, "total_acquisition_cost": cost,
            "roi_pct": roi, "confidence_score": confidence, "deal_score": score,
            "authenticity_flag": authenticity_flag}
