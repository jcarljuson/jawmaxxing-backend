from fastapi import APIRouter, File, UploadFile, Depends, HTTPException, Request
import google.generativeai as genai
import os
from dotenv import load_dotenv
import json
from auth import oauth2_scheme, get_current_user

load_dotenv(override=True)
router = APIRouter()

# Ensure we limit size and enforce zero-retention (in memory only)
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5MB

@router.post("/analyze")
async def analyze_face(
    request: Request,
    file: UploadFile = File(...)
):
    try:
        contents = await file.read()
        
        if len(contents) > MAX_IMAGE_SIZE:
            raise HTTPException(status_code=400, detail="Image size exceeds 5MB limit.")
            
        mime_type = "image/jpeg"
        if file.content_type and file.content_type.startswith("image/"):
            mime_type = file.content_type

        # Zero-retention policy: File is read into 'contents' memory, NEVER saved to disk.
        
        image_parts = [
            {
                "mime_type": mime_type,
                "data": contents
            }
        ]

        # Strict Prompting to return only the JSON schema needed for the Dashboard/Analysis UI
        prompt = """
        You are an expert clinical facial aesthetic analyst. Conduct a BRUTALLY HONEST, strictly objective biometric analysis of the provided portrait.
        
        RULE 1: VERIFY HUMAN FACE. Replace all numbers with 0 and set tier to "NON_HUMAN" if there is no clear human face in the image, or if it is heavily obscured.
        RULE 2: NO LAZY COPYING. You MUST meticulously calculate REAL metrics based on the specific face. Do NOT copy the schema examples. Most people score between 4.0 and 6.0. Only top 1% get 8.0+.
        RULE 3: VARIETY. Use completely different structural descriptors for each person. Vary the potential based on age, body fat, and grooming.
        RULE 4: BENCHMARKING. You must explicitly benchmark this face against top-tier aesthetic models for your 1-10 scoring. For males, 9.5+ benchmark references include Francisco Lachowski, Jordan Barrett, Sean O'Pry, Hernan Drago, and Henry Cavill. For females, benchmark references include Adriana Lima, Monica Bellucci, Taylor Hill, and Angelina Jolie. Use their structural harmony as the absolute ceiling for a 10/10 score.
        RULE 5: HARSH DISTRIBUTION. Most inputs are average humans. You are REQUIRED to map scores exactly to these Tiers: Under 3.0 = Sub3. 3.0 to 4.0 = LTN. 4.0 to 5.5 = MTN. 5.5 to 7.0 = HTN. 7.0 to 8.5 = Chadlite. 8.5+ = Chad.
        RULE 6: NO FALSE CHADS. You are ABSOLUTELY FORBIDDEN to output "Chad" if the overall_psl mathematical score is less than 8.5. If you output Chad for a 3.0 photo, you break clinical rules. Output "LTN" or "Sub3" exactly if the photo is average or flawed.
        
        You MUST respond ONLY with a raw JSON object exactly matching this schema. Do not use markdown blocks.

        {
          "is_human": true,
          "tier": "Sub3 | LTN | MTN | HTN | Chadlite | Chad | NON_HUMAN",
          "overall_psl": <float 1.0 to 10.0>,
          "percentile": <float 1.0 to 99.9>,
          "symmetry": <float 0.0 to 100.0>,
          "eyes_canthal_tilt": {"score": <float 1-10>, "description": "<detailed honest critique>"},
          "midface_ratio": {"score": <float 1-10>, "description": "<detailed honest critique>"},
          "lower_third_jaw": {"score": <float 1-10>, "description": "<detailed honest critique>"},
          "upper_third_score": <float 1-10>,
          "overall_potential": "MAXIMIZED | SIGNIFICANT IMPROVEMENT POSSIBLE | VAST IMPROVEMENT REQUIRED"
        }
        """

        try:
            api_keys = [os.environ.get("GEMINI_API_KEY"), "AIzaSyDilil4XHbcxiHGCTK7JLqNV3rJfj5ilIs"]
            response = None
            for key in api_keys:
                if not key: continue
                try:
                    genai.configure(api_key=key)
                    model = genai.GenerativeModel('gemini-2.5-flash')
                    response = model.generate_content([image_parts[0], prompt])
                    break
                except Exception as api_err:
                    if "429" in str(api_err) or "quota" in str(api_err).lower() or "exhausted" in str(api_err).lower():
                        continue
                    raise api_err
            
            if not response:
                raise Exception("API_KEYS_EXHAUSTED")
            
            # Parse output safely
            result_text = response.text.strip()
            if result_text.startswith("```json"):
                result_text = result_text[7:-3]
                
            analysis_data = json.loads(result_text)
            
            # Master override: Force Tiers Mathematically
            psl = float(analysis_data.get("overall_psl", 5.0))
            if psl < 3.0: analysis_data["tier"] = "Sub3"
            elif psl < 4.0: analysis_data["tier"] = "LTN"
            elif psl < 5.5: analysis_data["tier"] = "MTN"
            elif psl < 7.0: analysis_data["tier"] = "HTN"
            elif psl < 8.5: analysis_data["tier"] = "Chadlite"
            else: analysis_data["tier"] = "Chad"
            
            return {"success": True, "analysis": analysis_data}
            
        except Exception as api_err:
            print(f"Gemini API failed, returning mock data: {api_err}")
            mock_data = {
              "is_human": True,
              "tier": "API_FAIL",
              "overall_psl": 0.0,
              "percentile": 0.0,
              "symmetry": 0.0,
              "eyes_canthal_tilt": {"score": 0.0, "description": f"API CRASHED: {str(api_err)}"},
              "midface_ratio": {"score": 0.0, "description": "Check Python Logs"},
              "lower_third_jaw": {"score": 0.0, "description": "Check Python Logs"},
              "upper_third_score": 0.0,
              "overall_potential": "API_FAIL"
            }
            return {"success": True, "analysis": mock_data}

    except Exception as e:
        print(f"Global API Error Caught: {str(e)}")
        mock_data = {
          "is_human": True,
          "tier": "API_FAIL",
          "overall_psl": 0.0,
          "percentile": 0.0,
          "symmetry": 0.0,
          "eyes_canthal_tilt": {"score": 0.0, "description": f"API CRASHED: {str(e)}"},
          "midface_ratio": {"score": 0.0, "description": "Check Python Logs"},
          "lower_third_jaw": {"score": 0.0, "description": "Check Python Logs"},
          "upper_third_score": 0.0,
          "overall_potential": "API_FAIL"
        }
        return {"success": True, "analysis": mock_data}
