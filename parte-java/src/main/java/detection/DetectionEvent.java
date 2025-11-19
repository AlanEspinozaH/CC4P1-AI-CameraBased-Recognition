/*
 * Click nbfs://nbhost/SystemFileSystem/Templates/Licenses/license-default.txt to change this license
 * Click nbfs://nbhost/SystemFileSystem/Templates/Classes/Class.java to edit this template
 */
package detection;

/** @author Alulo */
public class DetectionEvent {
    private final String cameraName;
    private final String label;
    private final double confidence;
    private final String timestampIso;
    private final String imagePath;

    public DetectionEvent(String cameraName, String label,
                          double confidence, String timestampIso,
                          String imagePath) {
        this.cameraName = cameraName;
        this.label = label;
        this.confidence = confidence;
        this.timestampIso = timestampIso;
        this.imagePath = imagePath;
    }

    public String getCameraName() { return cameraName; }
    public String getLabel() { return label; }
    public double getConfidence() { return confidence; }
    public String getTimestampIso() { return timestampIso; }
    public String getImagePath() { return imagePath; }

    // Formato simple, una línea de texto. Luego lo puedes cambiar a JSON.
    public String toLine() {
        return cameraName + "|" + label + "|" + confidence + "|" +
               timestampIso + "|" + imagePath;
    }

    public static DetectionEvent fromLine(String line) {
        String[] parts = line.split("\\|");
        if (parts.length != 5) {
            throw new IllegalArgumentException("Invalid line: " + line);
        }
        return new DetectionEvent(
            parts[0],
            parts[1],
            Double.parseDouble(parts[2]),
            parts[3],
            parts[4]
        );
    }
}
