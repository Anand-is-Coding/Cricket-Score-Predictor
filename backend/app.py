from flask import Flask, request, jsonify
from flask_cors import CORS
import random

# Initialize the Flask application
app = Flask(__name__)
# Enable Cross-Origin Resource Sharing (CORS) to allow the frontend to communicate with this backend
CORS(app)

# --- IPL Team Data ---
# In a real-world application, this would come from a database.
IPL_TEAMS = {
    "Chennai Super Kings": {"strength": 8.5, "color": "bg-yellow-400"},
    "Mumbai Indians": {"strength": 8.8, "color": "bg-blue-600"},
    "Royal Challengers Bengaluru": {"strength": 8.2, "color": "bg-red-600"},
    "Kolkata Knight Riders": {"strength": 8.4, "color": "bg-purple-800"},
    "Sunrisers Hyderabad": {"strength": 8.6, "color": "bg-orange-500"},
    "Delhi Capitals": {"strength": 7.9, "color": "bg-blue-500"},
    "Punjab Kings": {"strength": 7.8, "color": "bg-red-500"},
    "Rajasthan Royals": {"strength": 8.3, "color": "bg-pink-500"},
    "Lucknow Super Giants": {"strength": 8.1, "color": "bg-cyan-400"},
    "Gujarat Titans": {"strength": 8.7, "color": "bg-indigo-900"}
}

@app.route('/predict/general', methods=['POST'])
def predict_general_score():
    """
    Endpoint for the General Cricket score predictor.
    It takes the current match state and predicts the final score.
    """
    try:
        data = request.get_json()
        
        # --- Input Validation ---
        total_overs = float(data['totalOvers'])
        score = float(data['score'])
        overs = float(data['overs'])
        wickets = int(data['wickets'])

        if overs <= 0 or wickets < 0 or wickets > 10 or score < 0 or overs > total_overs:
            return jsonify({"error": "Invalid input data provided."}), 400

        # --- Prediction Logic (Server-side) ---
        # This logic mimics the original frontend calculation.
        # A real backend would use a trained machine learning model here.
        # For example: model = joblib.load('score_predictor.pkl'); model.predict(...)
        
        remaining_overs = total_overs - overs
        remaining_wickets = 10 - wickets
        current_rr = score / overs
        
        acceleration_factor = 1.0
        # Batting acceleration in the final 40% of overs
        if remaining_overs < total_overs * 0.4:
            acceleration_factor += 0.1 * (remaining_wickets / 2)
        # Bonus for high run rate
        if current_rr > 8 and total_overs == 20:
            acceleration_factor += 0.2
        if current_rr > 6 and total_overs == 50:
            acceleration_factor += 0.15
        # Penalty for losing too many wickets
        if wickets > 7:
            acceleration_factor -= 0.4
            
        projected_rr = current_rr * acceleration_factor
        additional_score = remaining_overs * projected_rr
        final_score = round(score + additional_score)

        # --- Determine Confidence and Key Factors ---
        confidence = 'Medium'
        if (overs / total_overs) > 0.75:
            confidence = 'High'
        elif (overs / total_overs) < 0.25:
            confidence = 'Low'
            
        key_factors = []
        if acceleration_factor > 1.2:
            key_factors.append("High acceleration expected in death overs.")
        if remaining_wickets > 6:
            key_factors.append("Strong batting lineup with wickets in hand.")
        if current_rr > 7:
            key_factors.append(f"Maintaining an excellent run rate of {current_rr:.2f}.")
        if wickets > 7:
            key_factors.append("Wickets falling, potential for collapse.")
        if not key_factors:
            key_factors.append("Prediction based on standard run rate projection.")

        # --- Prepare Response ---
        response = {
            "predictedScore": final_score,
            "scoreRange": f"Range: {final_score - 12} - {final_score + 12}",
            "currentRunRate": f"{current_rr:.2f}",
            "projectedRunRate": f"{projected_rr:.2f}",
            "confidenceLevel": confidence,
            "keyFactors": key_factors
        }
        return jsonify(response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/predict/ipl', methods=['POST'])
def predict_ipl_winner():
    """
    Endpoint for the IPL winner predictor.
    It takes team and match details to predict the winner.
    """
    try:
        data = request.get_json()
        
        # --- Input Data ---
        team1_name = data['team1']
        team2_name = data['team2']
        batting_first = data['battingFirst']
        live_score = data.get('iplCurrentScore')
        live_overs = data.get('iplOversCompleted')
        live_wickets = data.get('iplWicketsLost')

        team1 = IPL_TEAMS[team1_name]
        team2 = IPL_TEAMS[team2_name]

        # --- Prediction Logic (Server-side) ---
        # This is a simplified strength-based model.
        # A real backend would use a more complex model considering historical data, player form, etc.
        strength1 = team1['strength']
        strength2 = team2['strength']
        
        prob1 = strength1 / (strength1 + strength2)
        
        # Small advantage for batting first
        if batting_first == team1_name:
            prob1 += 0.02
        else:
            prob1 -= 0.02

        live_factors_text = "Pre-match analysis based on team strength."
        # Adjust probabilities based on live match data if provided
        if live_score and live_overs and float(live_overs) > 0:
            live_rr = float(live_score) / float(live_overs)
            batting_team_name = batting_first
            
            if live_rr > 9.5: # Good start for batting team
                if batting_team_name == team1_name: prob1 += 0.15
                else: prob1 -= 0.15
                live_factors_text = f"{batting_team_name} batting at an excellent rate of {live_rr:.2f}."
            elif live_rr < 6.5: # Poor start for batting team
                if batting_team_name == team1_name: prob1 -= 0.15
                else: prob1 += 0.15
                live_factors_text = f"{batting_team_name} are being restricted by strong bowling."

        # Clamp probability between 10% and 90%
        prob1 = max(0.1, min(0.9, prob1))
        prob2 = 1 - prob1
        
        winner_name = team1_name if prob1 > prob2 else team2_name
        winner_strength = strength1 if prob1 > prob2 else strength2
        projected_score = round(150 + (winner_strength * random.uniform(7.5, 9.5)))

        confidence_diff = abs(prob1 - prob2)
        if confidence_diff > 0.3:
            confidence_level = "High"
        elif confidence_diff < 0.1:
            confidence_level = "Low - Close Match"
        else:
            confidence_level = "Medium"
        
        analysis_factors = [
            f"{team1_name} strength: {strength1}/10",
            f"{team2_name} strength: {strength2}/10",
            live_factors_text
        ]
        
        # --- Prepare Response ---
        response = {
            "predictedWinner": winner_name,
            "winnerProjectedScore": f"Projected Score: {projected_score}",
            "team1": {"name": team1_name, "probability": f"{(prob1 * 100):.1f}%", "probValue": prob1, "color": team1['color']},
            "team2": {"name": team2_name, "probability": f"{(prob2 * 100):.1f}%", "probValue": prob2, "color": team2['color']},
            "confidenceLevel": confidence_level,
            "matchType": "High Scoring" if projected_score > 190 else "Balanced",
            "analysisFactors": analysis_factors
        }
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    # Runs the Flask app on localhost, port 5000
    app.run(debug=True)
