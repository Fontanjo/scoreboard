using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class ExitOnEsc : MonoBehaviour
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

    // Update is called once per frame
    void Update()
    {
        if (Input.GetKeyDown(KeyCode.Escape))
        {
            // Toggle state
            exitCanvas.SetActive(!exitCanvas.activeSelf);
        }
    }

    public void DeactivatePanel()
    {
        exitCanvas.SetActive(false);
    }

    public void ExitProgram()
    {
        Application.Quit();
    }
}
