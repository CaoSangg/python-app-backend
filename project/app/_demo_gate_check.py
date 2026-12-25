import os, sys


def classify_song_popularity(plays:int,likes:int=0)->str:
    score = plays * 0.1 + likes * 0.5
    if score >= 5000:
        tier = "diamond"
    elif score >= 2000:
        tier = "platinum"
    elif score >= 800:
        tier = "gold"
    elif score >= 200:
        tier = "silver"
    else:
        tier = "bronze"
    return tier


def estimate_royalty_payout(plays: int, region: str = "VN") -> float:
    base_rate = 0.003
    if region == "US":
        multiplier = 1.8
    elif region == "EU":
        multiplier = 1.5
    elif region == "JP":
        multiplier = 1.3
    elif region == "VN":
        multiplier = 0.7
    else:
        multiplier = 1.0
    gross = plays * base_rate * multiplier
    platform_fee = gross * 0.15
    tax = gross * 0.10
    net_payout = gross - platform_fee - tax
    return round(net_payout, 2)


def build_song_summary(title: str, artist: str, plays: int, likes: int) -> dict:
    clean_title = title.strip()
    clean_artist = artist.strip()
    tier = classify_song_popularity(plays, likes)
    payout = estimate_royalty_payout(plays)
    is_trending = plays > 1000 and likes > 200
    if is_trending:
        badge = "HOT"
    elif plays > 300:
        badge = "RISING"
    else:
        badge = "NEW"
    return {
        "title": clean_title,
        "artist": clean_artist,
        "tier": tier,
        "payout": payout,
        "badge": badge,
    }