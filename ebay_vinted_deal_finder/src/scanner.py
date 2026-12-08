from datetime import datetime, timezone
from src.config import CATEGORIES

def _money(value):
    try: return float(value.get("value", 0))
    except (AttributeError, TypeError, ValueError): return 0.0

def scan_all(client, selected, max_results=50, uk_only=True, buy_now=True):
    found, seen = [], set()
    for category in selected:
        config = CATEGORIES[category]
        for query in config["queries"]:
            items = client.search(query, limit=max_results, uk_only=uk_only, buy_now=buy_now)
            for item in items:
                item_id = item.get("itemId")
                if not item_id or item_id in seen: continue
                seen.add(item_id)
                price = _money(item.get("price"))
                shipping_options = item.get("shippingOptions") or []
                postage = min([_money(x.get("shippingCost")) for x in shipping_options if x.get("shippingCost")], default=0.0)
                seller = item.get("seller") or {}
                found.append({
                    "item_id": item_id, "matched_category": category,
                    "title": item.get("title", ""), "ebay_price": price, "postage": postage,
                    "currency": (item.get("price") or {}).get("currency", "GBP"),
                    "condition": item.get("condition", "Unknown"),
                    "seller": seller.get("username", "Unknown"),
                    "item_url": item.get("itemWebUrl", ""),
                    "image_url": (item.get("image") or {}).get("imageUrl", ""),
                    "listing_date": item.get("itemCreationDate"),
                    "scanned_at": datetime.now(timezone.utc).isoformat(),
                    "authenticity_flag": False,
                })
    return found
