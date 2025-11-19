/*
 * Click nbfs://nbhost/SystemFileSystem/Templates/Licenses/license-default.txt to change this license
 * Click nbfs://nbhost/SystemFileSystem/Templates/Classes/Class.java to edit this template
 */
package detection;

/** @author Alulo */

import common.Config;
import java.io.*;
import java.net.ServerSocket;
import java.net.Socket;
import java.time.Instant;
import java.time.format.DateTimeFormatter;
import java.util.List;
/**
 * Servidor de detección/registro.
 *
 * Protocolo de texto muy simple (para empezar):
 *
 *  - El cliente envía un comando en una línea:
 *      GET_DETECTIONS
 *
 *  - El servidor responde:
 *      N              (número de detecciones)
 *      linea_1
 *      linea_2
 *      ...
 *      linea_N
 *      END
 *
 *  Cada línea_i es DetectionEvent.toLine().
 *
 * Puedes ampliar el protocolo luego (por ejemplo,
 * permitir que productores externos manden ADD_DETECTION ...).
 */
public class DetectionServer {

    private final DetectionLog log = new DetectionLog();
    private volatile boolean running = true;

    public static void main(String[] args) {
        DetectionServer server = new DetectionServer();
        server.start();
    }

    public void start() {
        // Arrancamos un hilo que simula cámaras generando detecciones
        Thread simulatorThread = new Thread(new CameraSimulator(log), "CameraSimulator");
        simulatorThread.setDaemon(true);
        simulatorThread.start();

        try (ServerSocket serverSocket =
                     new ServerSocket(Config.DETECTION_SERVER_PORT)) {

            System.out.println("DetectionServer escuchando en puerto "
                               + Config.DETECTION_SERVER_PORT);

            while (running) {
                Socket clientSocket = serverSocket.accept();
                System.out.println("Nuevo cliente desde " + clientSocket.getRemoteSocketAddress());
                Thread t = new Thread(
                    new ClientHandler(clientSocket, log),
                    "ClientHandler-" + clientSocket.getPort()
                );
                t.start();
            }
        } catch (IOException e) {
            e.printStackTrace();
        }

        System.out.println("DetectionServer detenido.");
    }

    // ------------ Hilo que atiende a cada cliente watcher ------------
    private static class ClientHandler implements Runnable {

        private final Socket socket;
        private final DetectionLog log;

        public ClientHandler(Socket socket, DetectionLog log) {
            this.socket = socket;
            this.log = log;
        }

        @Override
        public void run() {
            try (
                BufferedReader in = new BufferedReader(
                        new InputStreamReader(socket.getInputStream(), "UTF-8"));
                BufferedWriter out = new BufferedWriter(
                        new OutputStreamWriter(socket.getOutputStream(), "UTF-8"))
            ) {
                String line;
                while ((line = in.readLine()) != null) {
                    line = line.trim();
                    if (line.equals("GET_DETECTIONS")) {
                        handleGetDetections(out);
                    } else if (line.equals("BYE")) {
                        break;
                    } else {
                        out.write("ERROR Unknown command: " + line);
                        out.newLine();
                        out.flush();
                    }
                }
            } catch (IOException e) {
                System.out.println("Cliente desconectado: " + e.getMessage());
            } finally {
                try {
                    socket.close();
                } catch (IOException ignored) {}
            }
        }

        private void handleGetDetections(BufferedWriter out) throws IOException {
            List<DetectionEvent> snapshot = log.snapshot();
            out.write(Integer.toString(snapshot.size()));
            out.newLine();
            for (DetectionEvent ev : snapshot) {
                out.write(ev.toLine());
                out.newLine();
            }
            out.write("END");
            out.newLine();
            out.flush();
        }
    }

    // ------------ Hilo que simula cámaras generando detecciones ------------
    private static class CameraSimulator implements Runnable {

        private final DetectionLog log;

        public CameraSimulator(DetectionLog log) {
            this.log = log;
        }

        @Override
        public void run() {
            int counter = 0;
            while (true) {
                try {
                    Thread.sleep(5000); // cada 5 segundos
                } catch (InterruptedException e) {
                    return;
                }
                counter++;
                String timestamp = DateTimeFormatter.ISO_INSTANT.format(Instant.now());
                DetectionEvent ev = new DetectionEvent(
                        "cam1",
                        "objeto_" + counter,
                        0.95,
                        timestamp,
                        "images/cam1_" + counter + ".jpg"
                );
                log.add(ev);
                System.out.println("Simulador agregó detección #" + counter);
            }
        }
    }
}
