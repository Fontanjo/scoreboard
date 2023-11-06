using UnityEngine.SceneManagement;
using UnityEngine;
using TMPro;

public class GameStarter : MonoBehaviour
{
    public TMP_InputField homeTeam, guestTeam;

    


    public void StartGame()
    {

        string homeTeamName = "Home";
        if (homeTeam.text != "")
        {
            homeTeamName = homeTeam.text;
        }

        PlayerPrefs.SetString("homeTeam", homeTeamName);


        string guestTeamName = "Guest";
        if (guestTeam.text != "")
        {
            guestTeamName = guestTeam.text;
        }

        PlayerPrefs.SetString("guestTeam", guestTeamName);

        SceneManager.LoadScene("Console");
    }
}
