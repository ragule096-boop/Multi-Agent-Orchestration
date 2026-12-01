package com.multiagent.orchestrator.repository;

import com.multiagent.orchestrator.entity.Task;
import org.springframework.data.jpa.repository.JpaRepository;

public interface TaskRepository extends JpaRepository<Task, Long> {

}