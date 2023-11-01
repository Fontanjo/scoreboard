using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class Settings : MonoBehaviour
{

    public Camera camera0;
    public Camera camera1;


    // Start is called before the first frame update
    void Start()
    {
        
    }

    // Update is called once per frame
    void Update()
    {
        
    }

    public void InvertDisplays()
    {
        // Set display 0 if it was 1 and vice versa
        camera0.targetDisplay = 1 - camera0.targetDisplay;
        camera1.targetDisplay = 1 - camera1.targetDisplay;
    }
}
