/*
 * Click nbfs://nbhost/SystemFileSystem/Templates/Licenses/license-default.txt to change this license
 * Click nbfs://nbhost/SystemFileSystem/Templates/Classes/Class.java to edit this template
 */
package watcher;

/** @author Alulo */
import detection.DetectionEvent;
import common.Config;


import java.io.*;
import java.net.Socket;
import java.util.ArrayList;
import java.util.List;

/**
 * Cliente vigilante: se conecta al DetectionServer, pide las detecciones
 * y las muestra por consola.
 */
public class WatcherClient {

    public static void main(String[] args) {
        new WatcherClient().runOnce();
    }

    public void runOnce() {
        try (Socket socket = new Socket("localhost", Config.DETECTION_SERVER_PORT);
             BufferedReader in = new BufferedReader(
                     new InputStreamReader(socket.getInputStream(), "UTF-8"));
             BufferedWriter out = new BufferedWriter(
                     new OutputStreamWriter(socket.getOutputStream(), "UTF-8"))
        ) {
            // Enviar comando
            out.write("GET_DETECTIONS");
            out.newLine();
            out.flush();

            // Leer respuesta
            String line = in.readLine();
            if (line == null) {
                System.out.println("Servidor cerró la conexión sin respuesta.");
                return;
            }

            int n = Integer.parseInt(line.trim());
            List<DetectionEvent> events = new ArrayList<>();
            for (int i = 0; i < n; i++) {
                String eventLine = in.readLine();
                if (eventLine == null) break;
                events.add(DetectionEvent.fromLine(eventLine));
            }
            String end = in.readLine(); // debería ser "END"

            System.out.println("Recibidas " + events.size() + " detecciones. END=" + end);
            int idx = 1;
            for (DetectionEvent ev : events) {
                System.out.printf("[%d] cam=%s label=%s conf=%.2f time=%s img=%s%n",
                        idx++,
                        ev.getCameraName(),
                        ev.getLabel(),
                        ev.getConfidence(),
                        ev.getTimestampIso(),
                        ev.getImagePath()
                );
            }

            // despedida opcional
            out.write("BYE");
            out.newLine();
            out.flush();

        } catch (IOException e) {
            e.printStackTrace();
        }
    }
}

