# government_data.py
import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
from dotenv import load_dotenv
import os
import time

load_dotenv()

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

class GovernmentDataFetcher:
    def __init__(self):
        self.data_gov_api_key = os.getenv("DATA_GOV_IN_API_KEY", "")
        self.sources = {
            "data.gov.in": {"base_url": "https://api.data.gov.in/resource/", "format": "json", "api_key": self.data_gov_api_key},
            "rbi": {"base_url": "https://www.rbi.org.in/",
                    "apis": {"key_stats": "https://www.rbi.org.in/Scripts/Data.aspx",
                             "forex": "https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx"}},
            "mospi": {"base_url": "https://www.mospi.gov.in/", "reports": "https://www.mospi.gov.in/web/mospi/reports-publications"},
            "agriculture": {"base_url": "https://agriculture.gov.in/"},
            "census": {"base_url": "https://censusindia.gov.in/"}
        }
        # Simple cache to avoid hitting APIs too frequently
        self.cache = {}
        self.last_request_time = 0
        self.request_delay = 1.0  # seconds between requests
        self.fallback_data = self._load_fallback_data()
    
    def _load_fallback_data(self):
        """Pre-loaded government data for common UPSC topics"""
        return {
            "agriculture": {
                "annual_crop_production": "330 million tonnes (2023)",
                "foodgrain_stock": "45 million tonnes (January 2024)",
                "agricultural_gdp_share": "18.3% of GDP (2022-23)",
                "major_crops": "Rice, Wheat, Sugarcane, Cotton, Pulses",
                "source": "Ministry of Agriculture & Farmers Welfare, Economic Survey 2023"
            },
            "economy": {
                "gdp_growth": "7.2% (2022-23)",
                "inflation": "5.5% (CPI, December 2023)", 
                "fiscal_deficit": "5.9% of GDP (2022-23)",
                "forex_reserves": "$620 billion (January 2024)",
                "source": "RBI Bulletin, Ministry of Finance"
            },
            "green revolution": {
                "initial_phase": "1966-1972 (Focused on wheat in Punjab, Haryana, UP)",
                "productivity_increase": "Wheat yield increased from 850 kg/ha to 2200 kg/ha",
                "current_challenges": "Groundwater depletion, soil degradation, regional disparities",
                "government_schemes": "National Mission on Sustainable Agriculture, PM-KISAN",
                "source": "Ministry of Agriculture, NITI Aayog Reports"
            },
            "demography": {
                "population": "1.428 billion (2023 estimate)",
                "literacy_rate": "77.7% (2021)",
                "sex_ratio": "1020 females per 1000 males (2021)",
                "urbanization_rate": "35.9% (2023)",
                "source": "Census of India, NSO Reports"
            },
            "education": {
                "gross_enrollment_ratio": "27.3% (Higher Education, 2022)",
                "number_of_universities": "1,113 (2023)",
                "literacy_rate": "77.7% (2021)",
                "source": "Ministry of Education, AISHE Report"
            }
        }

    def _rate_limit(self):
        """Enforce a delay between requests to be respectful to servers"""
        current_time = time.time()
        if current_time - self.last_request_time < self.request_delay:
            time.sleep(self.request_delay - (current_time - self.last_request_time))
        self.last_request_time = time.time()

    def detect_government_data_needs(self, query: str) -> List[str]:
        data_needs = []
        q = query.lower()
        if any(t in q for t in ["gdp","inflation","cpi","wpi","iip","fdi","forex","reserves","fiscal deficit","current account","bop","export","import","growth rate","unemployment","gst"]):
            data_needs.append("economic_data")
        if any(t in q for t in ["population","census","demograph","literacy","sex ratio","birth rate","death rate","migration"]):
            data_needs.append("demographic_data")
        if any(t in q for t in ["poverty","unemployment","health","education","nutrition","sanitation","drinking water","electricity","housing"]):
            data_needs.append("social_data")
        if any(t in q for t in ["crop","agriculture","yield","production","monsoon","irrigation","msp","mandi","food grain"]):
            data_needs.append("agricultural_data")
        if any(t in q for t in ["highway","road","railway","port","airport","power","energy","renewable","telecom","digital","broadband","transport","vehicle"]):
            data_needs.append("infrastructure_data")
        return list(dict.fromkeys(data_needs))

    def get_fallback_data(self, query: str) -> Optional[Dict[str, Any]]:
        """Get fallback data when live sources are unavailable"""
        query_lower = query.lower()
        
        if any(keyword in query_lower for keyword in ["agricultur", "crop", "farm", "yield", "production"]):
            return {
                "source": "Ministry of Agriculture & Farmers Welfare (Fallback Data)",
                "data": self.fallback_data["agriculture"],
                "relevance": "high",
                "last_updated": "2023"
            }
        elif any(keyword in query_lower for keyword in ["economy", "gdp", "inflation", "fiscal", "export", "import"]):
            return {
                "source": "Ministry of Finance/RBI (Fallback Data)", 
                "data": self.fallback_data["economy"],
                "relevance": "high",
                "last_updated": "2023"
            }
        elif any(keyword in query_lower for keyword in ["green revolution", "agricultural policy"]):
            return {
                "source": "Ministry of Agriculture (Fallback Data)",
                "data": self.fallback_data["green revolution"],
                "relevance": "high", 
                "last_updated": "2023"
            }
        elif any(keyword in query_lower for keyword in ["population", "census", "demograph", "literacy"]):
            return {
                "source": "Census of India (Fallback Data)",
                "data": self.fallback_data["demography"],
                "relevance": "high",
                "last_updated": "2023"
            }
        elif any(keyword in query_lower for keyword in ["education", "school", "university", "literacy"]):
            return {
                "source": "Ministry of Education (Fallback Data)",
                "data": self.fallback_data["education"],
                "relevance": "high",
                "last_updated": "2023"
            }
        return None

    # --- Fetchers (same behavior as your original) ---
    def _fetch_rbi_economic_data(self, query: str) -> Optional[Dict[str, Any]]:
        cache_key = f"rbi_{hash(query)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        try:
            self._rate_limit()
            r = requests.get("https://www.rbi.org.in/Scripts/Data.aspx", timeout=10)
            if r.status_code == 200:
                soup = BeautifulSoup(r.content, 'html.parser')
                indicators = {}
                for table in soup.find_all('table'):
                    for row in table.find_all('tr'):
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 2:
                            k = cells[0].get_text(strip=True)
                            v = cells[1].get_text(strip=True)
                            if k and v:
                                indicators[k] = v
                if indicators:
                    result = {"source": "Reserve Bank of India", "data": indicators,
                            "last_updated": datetime.now().strftime("%Y-%m-%d"), "relevance": "high"}
                    self.cache[cache_key] = result
                    return result
            return None
        except Exception as e:
            logger.error(f"RBI fetch error: {e}")
            return None

    def _fetch_mospi_economic_data(self, query: str) -> Optional[Dict[str, Any]]:
        cache_key = f"mospi_{hash(query)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        try:
            self._rate_limit()
            r = requests.get("https://www.mospi.gov.in/web/mospi/reports-publications", timeout=10)
            if r.status_code == 200:
                soup = BeautifulSoup(r.content, 'html.parser')
                reports = []
                for link in soup.find_all('a', href=True):
                    text = link.get_text(strip=True)
                    if any(t in text.lower() for t in ["gdp","national income","economic survey","annual report"]):
                        href = link['href']
                        url = href if href.startswith("http") else f"https://www.mospi.gov.in{href}"
                        reports.append({"title": text, "url": url})
                if reports:
                    result = {"source": "MOSPI", "reports": reports[:5],
                            "last_updated": datetime.now().strftime("%Y-%m-%d"), "relevance": "high"}
                    self.cache[cache_key] = result
                    return result
            return None
        except Exception as e:
            logger.error(f"MOSPI fetch error: {e}")
            return None

    def _fetch_datagov_in_data(self, query: str, category: str) -> Optional[Dict[str, Any]]:
        cache_key = f"datagov_{category}_{hash(query)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        try:
            self._rate_limit()
            base = "https://api.data.gov.in/catalog/v1/search"
            params = {"format":"json", "filters[category]": category, "limit": 10, "api-key": self.data_gov_api_key}
            r = requests.get(base, params=params, timeout=10)
            if r.status_code == 200:
                data = r.json()
                recs = data.get("records", [])
                if recs:
                    # simple relevance
                    q = query.lower().split()
                    scored = []
                    for rec in recs:
                        title = (rec.get("title") or "").lower()
                        desc = (rec.get("description") or "").lower()
                        score = sum(3 for t in q if t in title) + sum(1 for t in q if t in desc)
                        if score > 0:
                            scored.append({
                                "title": rec.get("title"),
                                "description": rec.get("description"),
                                "url": rec.get("url", "#"),
                                "relevance_score": score
                            })
                    if scored:
                        scored.sort(key=lambda x: x["relevance_score"], reverse=True)
                        best = scored[0]
                        result = {"source": "data.gov.in", "dataset": best,
                                "category": category, "relevance": "high" if best["relevance_score"]>5 else "medium"}
                        self.cache[cache_key] = result
                        return result
            return None
        except Exception as e:
            logger.error(f"data.gov.in fetch error: {e}")
            return None

    def _fetch_census_data(self, query: str) -> Optional[Dict[str, Any]]:
        cache_key = f"census_{hash(query)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        try:
            self._rate_limit()
            r = requests.get("https://censusindia.gov.in/census.website/", timeout=10)
            if r.status_code == 200:
                soup = BeautifulSoup(r.content, 'html.parser')
                links = []
                for a in soup.find_all('a', href=True):
                    text = a.get_text(strip=True)
                    if any(t in text.lower() for t in ["census","population","demography"]):
                        href = a['href']
                        url = href if href.startswith("http") else f"https://censusindia.gov.in{href}"
                        links.append({"title": text, "url": url})
                if links:
                    result = {"source": "Census of India", "data_links": links[:5],
                            "last_updated": "2021", "relevance": "high"}
                    self.cache[cache_key] = result
                    return result
            return None
        except Exception as e:
            logger.error(f"Census fetch error: {e}")
            return None

    def _fetch_health_data(self, query: str):        
        return self._fetch_datagov_in_data(query, "health") or self._fetch_datagov_in_data(query, "healthcare")
    
    def _fetch_education_data(self, query: str):     
        return self._fetch_datagov_in_data(query, "education")
    
    def _fetch_agriculture_ministry_data(self, query: str):
        cache_key = f"agri_{hash(query)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        try:
            self._rate_limit()
            r = requests.get("https://agriculture.gov.in/", timeout=10)
            if r.status_code == 200:
                soup = BeautifulSoup(r.content, 'html.parser')
                links = []
                for a in soup.find_all('a', href=True):
                    text = a.get_text(strip=True)
                    if any(t in text.lower() for t in ["crop","production","yield","msp","scheme","mandi"]):
                        href = a['href']
                        url = href if href.startswith("http") else f"https://agriculture.gov.in{href}"
                        links.append({"title": text, "url": url})
                if links:
                    result = {"source": "Ministry of Agriculture & FW", "data_links": links[:5],
                            "last_updated": datetime.now().strftime("%Y-%m-%d"), "relevance": "high"}
                    self.cache[cache_key] = result
                    return result
            return None
        except Exception as e:
            logger.error(f"Agriculture fetch error: {e}")
            return None
            
    def _fetch_morth_data(self, query: str):         
        return self._fetch_datagov_in_data(query, "transport")
    
    def _fetch_power_ministry_data(self, query: str): 
        return self._fetch_datagov_in_data(query, "power")

    # --- Formatting helpers (same logic as yours) ---
    def format_government_data_for_prompt(self, gov_data: Dict[str, Any]) -> str:
        if not gov_data: return ""
        text = "\n\nGOVERNMENT DATA (Official sources):\n"
        if "combined_text" in gov_data:
            text += gov_data["combined_text"] + "\n"
        else:
            if 'data' in gov_data:
                for k, v in gov_data['data'].items():
                    text += f"- {k}: {v}\n"
            elif 'dataset' in gov_data:
                ds = gov_data['dataset']
                text += f"- Dataset: {ds.get('title','N/A')}\n- Description: {ds.get('description','N/A')}\n- URL: {ds.get('url','N/A')}\n"
            elif 'reports' in gov_data:
                text += "Available reports:\n"
                for r in gov_data['reports']:
                    text += f"- {r.get('title','N/A')}: {r.get('url','N/A')}\n"
            elif 'data_links' in gov_data:
                text += "Available data:\n"
                for l in gov_data['data_links']:
                    text += f"- {l.get('title','N/A')}: {l.get('url','N/A')}\n"
        if 'last_updated' in gov_data: text += f"- Last updated: {gov_data['last_updated']}\n"
        if 'sources' in gov_data:      text += "- Sources: " + ", ".join(gov_data['sources']) + "\n"
        text += f"- Relevance to query: {gov_data.get('relevance','unknown')}\n"
        return text

    # --- NEW: merge + one-shot collector used by the Agent tool ---
    def merge_results(self, lst: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not lst: return {}
        combined_texts, sources = [], []
        for gd in lst:
            src = gd.get("source") or gd.get("dataset", {}).get("title") or "Government source"
            sources.append(src)
            if "data" in gd:
                items = [f"{k}: {v}" for k,v in gd["data"].items()]
                combined_texts.append(f"{src} - " + "; ".join(items))
            elif "dataset" in gd:
                ds = gd["dataset"]
                combined_texts.append(f"{src} - Dataset: {ds.get('title','N/A')} ({ds.get('url','')})")
            elif "reports" in gd:
                combined_texts.append(f"{src} - Reports: " + "; ".join([r.get('title','N/A') for r in gd.get('reports',[])]))
            elif "data_links" in gd:
                combined_texts.append(f"{src} - Links: " + "; ".join([l.get('title','N/A') for l in gd.get('data_links',[])]))
        return {"combined_text": "\n".join(combined_texts), "sources": list(dict.fromkeys(sources))}

    def collect_for_query(self, query: str) -> Dict[str, Any]:
        needs = self.detect_government_data_needs(query)
        results = []
        
        for need in needs:
            try:
                if need == "economic_data":       res = self.fetch_economic_data(query)
                elif need == "demographic_data":  res = self.fetch_demographic_data(query)
                elif need == "social_data":       res = self.fetch_social_data(query)
                elif need == "agricultural_data": res = self.fetch_agricultural_data(query)
                elif need == "infrastructure_data": res = self.fetch_infrastructure_data(query)
                else: res = None
                
                # If no result from live fetch, try fallback
                if not res:
                    res = self.get_fallback_data(query)
                    
                if res: results.append(res)
            except Exception as e:
                logger.error(f"Gov fetch error ({need}): {e}")
                # Try fallback on error too
                fallback_res = self.get_fallback_data(query)
                if fallback_res: results.append(fallback_res)
        
        merged = self.merge_results(results) if results else {}
        return {
            "text_block": (("GOVERNMENT DATA (Official sources):\n" + merged["combined_text"]) if merged else ""),
            "sources": merged.get("sources", []),
            "raw": results
        }

    # public fetchers used above
    def fetch_economic_data(self, q):      
        return self._fetch_rbi_economic_data(q) or self._fetch_mospi_economic_data(q) or self._fetch_datagov_in_data(q,"economic")
    
    def fetch_demographic_data(self, q):   
        return self._fetch_census_data(q) or self._fetch_datagov_in_data(q,"demographic")
    
    def fetch_social_data(self, q):        
        return self._fetch_health_data(q) or self._fetch_education_data(q) or self._fetch_datagov_in_data(q,"social")
    
    def fetch_agricultural_data(self, q):  
        return self._fetch_agriculture_ministry_data(q) or self._fetch_datagov_in_data(q,"agriculture")
    
    def fetch_infrastructure_data(self, q):
        return self._fetch_morth_data(q) or self._fetch_power_ministry_data(q) or self._fetch_datagov_in_data(q,"infrastructure")

government_fetcher = GovernmentDataFetcher()