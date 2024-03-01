# Scoreboard

Welcome to the Scoreboard project! This program, built with Unity, serves as a scoreboard for non-professional Unihockey games (or similar sports). The latest versions for Windows and Linux are available in the repository, allowing users to use the scoreboard without the need to install Unity. You can also modify the source code and build your custom versions if desired.

## Features

- **Dual Screen Support:** Ensure that your PC has a second screen connected before opening the program.

- **Console Screen:**
  - Start/stop the game timer.
  - Add/remove points for each team.
  - Add penalties for players.
  - Initiate time-outs.
  - ...

- **Display Screen:**
  - Real-time updates on game time.
  - Scores for both teams.
  - Active penalties.
  - Other relevant game information.

## Screenshots

*Console Screen: User interface for game control.*

![Console Screen](./Figures/Console.png)


*Display Screen: Real-time updates for players and the audience.*

![Display Screen](./Figures/Screen.png)

## Getting Started

1. **Download and Install:**
   - Download the latest release for your operating system from the [Releases](/LatestBuild) page.
   - Unzip the folder
   - For Windows users, run the `Scoreboard.exe` file.
   - For Linux users, run the `Scoreboard_v0.9.x86_64` executable.
   - *For iOS users, consider changing to an operating system that doesn't monopolize the production of their software.*

2. **Usage:**
   - Ensure the second screen is connected.
   - Run the program.
   - Insert team names, then press enter (or click on the green button)
   - Use the console screen to control the game.
   - If the display screen and the console are inverted, click on the "Invert displays" button:

   <img src="./Figures/invert_displays.drawio.png" width="200">
   <!-- ![Invert Displays](./Figures/invert_displays.drawio.png) -->

## Technical Details

- **Maximum Contemporary Penalties:** 4
- **Keyboard Shortcuts:**
  - Start/stop timer: Spacebar
  - Quit: Esc

## Building from Source

If you want to modify the program or build it from the source code, follow these steps:

1. **Prerequisites:**
   - Install Unity on your machine.

2. **Clone the Repository:**
   ```bash
   git clone git@github.com:Fontanjo/scoreboard.git
   ```

3. **Open in Unity:**
    - Open the Unity project.

4. **Make Changes:**
    - Modify the source code as needed.

5. **Build:**
    - Build the project using Unity's build functionality.



## Contributing

If you have ideas for improvements, feel free to contribute! Fork the repository, make your changes, and submit a pull request.

## License

This project is licensed under the [MIT License](LICENSE.md) - see the [LICENSE.md](LICENSE.md) file for details.
