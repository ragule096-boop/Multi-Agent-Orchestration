
package com.multiagent.orchestrator.controller;

import com.multiagent.orchestrator.entity.Task;
import com.multiagent.orchestrator.repository.TaskRepository;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import tools.jackson.databind.ObjectMapper;

import java.util.List;
import java.util.Map;

@CrossOrigin(originPatterns = "http://localhost:*")
@RestController
@RequestMapping("/api")
public class TaskController {

    private final RestTemplate restTemplate;
    private final TaskRepository taskRepository;
    private final ObjectMapper objectMapper;

    private final String n8nUrl =
            "http://localhost:5678/webhook/coding-task";

    public TaskController(
            TaskRepository taskRepository,
            ObjectMapper objectMapper) {

        this.taskRepository = taskRepository;
        this.objectMapper = objectMapper;
        this.restTemplate = new RestTemplate();
    }

    @PostMapping("/task")
    public Map<String, Object> executeTask(
            @RequestBody Map<String, String> request) {

        String taskInput = request.get("task");

        if (taskInput == null || taskInput.isBlank()) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "Task cannot be empty"
            );
        }

        // Prepare request for n8n
        Map<String, String> body = Map.of(
                "task", taskInput
        );

        // Call n8n and receive the multi-agent result
        Map response;

        try {
            response = restTemplate.postForObject(
                    n8nUrl,
                    body,
                    Map.class
            );

        } catch (ResourceAccessException error) {

            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY,
                    "Cannot connect to n8n. Check whether n8n is running.",
                    error
            );

        } catch (HttpStatusCodeException error) {

            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY,
                    "n8n returned an error: " + error.getResponseBodyAsString(),
                    error
            );
        }

        if (response == null) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY,
                    "No response received from n8n"
            );
        }

        // Create Task entity
        Task newTask = new Task();

        newTask.setTask(taskInput);

        // Store complete multi-agent response
        newTask.setResponse(
                objectMapper.writeValueAsString(response)
        );

        newTask.setStatus("COMPLETED");

        // Save task in MySQL
        Task savedTask = taskRepository.save(newTask);

        // Return result to client
        return Map.of(
                "id", savedTask.getId(),
                "task", savedTask.getTask(),
                "response", response,
                "status", savedTask.getStatus()
        );
    }

    // Get previous task history
    @GetMapping("/tasks")
    public List<Task> getTaskHistory() {

        return taskRepository.findAll();
    }
}
