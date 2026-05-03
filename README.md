# DSO Planner

DSO Planner is a specialized web application designed for astrophotographers to plan deep-sky imaging sessions with precision. By inputting an observation location, equipment specifications, and target parameters, users can systematically evaluate the observability of celestial objects to optimize their imaging schedules.

## Features

- **Automated Observability Computation**: Calculates visibility windows for deep-sky objects based on user-defined minimum altitude thresholds.
- **Dynamic Altitude Plotting**: Generates altitude versus time curves for optimal imaging targets.
- **Field of View (FOV) Overlay**: Provides a reference estimation of the camera and telescope field of view.
- **Lunar Interference Warnings**: Computes lunar phase and separation distance from targets to mitigate light pollution and gradients.
- **Exportable Itineraries**: Generates a comprehensive PDF schedule, including target sequences and transit times, for use in the field.

## Setup Instructions

1. Ensure Python 3.8 or higher is installed.
2. Clone this repository to your local machine.
3. Install the necessary dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Launch the application:

   ```bash
   streamlit run app.py
   ```

## Architecture Notes

This project leverages Streamlit for the user interface, Astropy and Astroplan for astronomical calculations, Geopy for location resolution, and Matplotlib for dynamic data visualization. 

### Deployment Considerations
While the project is built on Streamlit, deploying natively to serverless platforms such as Vercel presents limitations due to Vercel's lack of persistent WebSocket support, which Streamlit relies upon for client-server communication. For cloud hosting, Streamlit Community Cloud, Render, or Railway are recommended alternatives to ensure full interactivity.

## License

This project is provided for educational and personal use.
