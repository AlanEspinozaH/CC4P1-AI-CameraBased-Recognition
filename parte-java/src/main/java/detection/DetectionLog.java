/*
 * Click nbfs://nbhost/SystemFileSystem/Templates/Licenses/license-default.txt to change this license
 * Click nbfs://nbhost/SystemFileSystem/Templates/Classes/Class.java to edit this template
 */
package detection;

/** @author Ululo */

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Log de detecciones en memoria.
 * Usa synchronized para evitar corrupción cuando varios hilos escriben/leen.
 */
public class DetectionLog {
    private final List<DetectionEvent> events = new ArrayList<>();

    public synchronized void add(DetectionEvent event) {
        events.add(event);
    }

    // Devuelve una copia para que el cliente no toque la lista interna
    public synchronized List<DetectionEvent> snapshot() {
        return new ArrayList<>(events);
    }

    public synchronized int size() {
        return events.size();
    }
}
