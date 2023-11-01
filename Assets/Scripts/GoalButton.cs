using UnityEngine;
using TMPro;

public class GoalButton : MonoBehaviour
{

    public TMP_Text textArea;


    public void IncreaseScore()
    {
        int currentScore = int.Parse(textArea.text);

        int newScore = currentScore + 1;

        textArea.text = "" + newScore;
    }

     public void DecreaseScore()
    {
        int currentScore = int.Parse(textArea.text);

        int newScore = currentScore - 1;

        textArea.text = "" + newScore;
    }
}
