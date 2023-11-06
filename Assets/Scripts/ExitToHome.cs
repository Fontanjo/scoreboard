using UnityEngine.SceneManagement;
using UnityEngine;

public class ExitToHome : MonoBehaviour
{
    public GameObject exitCanvas;

    // Start is called before the first frame update
    void Start()
    {
        if (exitCanvas != null)
        {
            exitCanvas.SetActive(false);
        } 
    }

    public void ActivatePanel()
    {
        exitCanvas.SetActive(true);
    }
    
    public void DeactivatePanel()
    {
        exitCanvas.SetActive(false);
    }

    public void GoHome()
    {
        SceneManager.LoadScene("Start");
    }
}
