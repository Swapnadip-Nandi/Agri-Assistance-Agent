"""
Custom JSON Time-Series Callback Handler for AgriAssist
Implements callback-based logging (NOT Python logging)
"""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from collections import defaultdict


class JSONTimeSeriesLogger:
    """
    JSON-based time-series logger for agent events
    Stores logs in chronological order with metadata
    """
    
    def __init__(self, log_dir: Path, session_id: Optional[str] = None):
        """
        Initialize JSON logger
        
        Args:
            log_dir: Directory to store log files
            session_id: Unique session identifier (auto-generated if not provided)
        """
        self.log_dir = Path(log_dir)
        self.session_id = session_id or str(uuid.uuid4())
        self.events: List[Dict[str, Any]] = []
        
        # Create log directories
        self.agents_log_dir = self.log_dir / "agents"
        self.sessions_log_dir = self.log_dir / "sessions"
        self.errors_log_dir = self.log_dir / "errors"
        
        for dir_path in [self.agents_log_dir, self.sessions_log_dir, self.errors_log_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
        
        # Session log file
        self.session_log_file = self.sessions_log_dir / f"session_{self.session_id}.json"
        
        # Agent-wise event counters
        self.agent_counters = defaultdict(int)
        
    def _get_timestamp(self) -> str:
        """Get ISO 8601 timestamp with timezone"""
        return datetime.now(timezone.utc).isoformat()
    
    def _generate_event_id(self, agent_name: str) -> str:
        """Generate unique event ID"""
        self.agent_counters[agent_name] += 1
        return f"evt_{agent_name}_{self.agent_counters[agent_name]:04d}"
    
    def log_event(
        self,
        agent_name: str,
        event_type: str,
        data: Dict[str, Any],
        agent_type: str = "adk",
        status: str = "success",
        confidence: Optional[float] = None,
        latency_ms: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Log a single event
        
        Args:
            agent_name: Name of the agent
            event_type: Type of event (e.g., 'agent_start', 'tool_call', 'llm_call')
            data: Event-specific data
            agent_type: 'adk' or 'langchain'
            status: 'success', 'error', 'warning'
            confidence: Confidence score (0.0 - 1.0)
            latency_ms: Event latency in milliseconds
            metadata: Additional metadata
        
        Returns:
            The logged event dictionary
        """
        event = {
            "timestamp": self._get_timestamp(),
            "event_id": self._generate_event_id(agent_name),
            "session_id": self.session_id,
            "agent_name": agent_name,
            "agent_type": agent_type,
            "event_type": event_type,
            "status": status,
            "data": data,
        }
        
        if confidence is not None:
            event["confidence"] = confidence
        
        if latency_ms is not None:
            event["latency_ms"] = latency_ms
        
        if metadata:
            event["metadata"] = metadata
        
        self.events.append(event)
        
        # Write to session log file (append)
        self._write_event_to_file(event)
        
        # Write to agent-specific log
        self._write_to_agent_log(agent_name, event)
        
        return event
    
    def _write_event_to_file(self, event: Dict[str, Any]):
        """Append event to session log file"""
        try:
            # Read existing events
            if self.session_log_file.exists():
                with open(self.session_log_file, 'r', encoding='utf-8') as f:
                    existing_events = json.load(f)
            else:
                existing_events = []
            
            # Append new event
            existing_events.append(event)
            
            # Write back
            with open(self.session_log_file, 'w', encoding='utf-8') as f:
                json.dump(existing_events, f, indent=2, ensure_ascii=False)
        except Exception as e:
            # Fallback to error log
            self._write_error_log(f"Failed to write event: {str(e)}", event)
    
    def _write_to_agent_log(self, agent_name: str, event: Dict[str, Any]):
        """Write event to agent-specific log"""
        try:
            date_str = datetime.now().strftime("%Y%m%d")
            agent_log_file = self.agents_log_dir / f"{agent_name}_{date_str}.json"
            
            # Read existing events
            if agent_log_file.exists():
                with open(agent_log_file, 'r', encoding='utf-8') as f:
                    existing_events = json.load(f)
            else:
                existing_events = []
            
            # Append new event
            existing_events.append(event)
            
            # Write back
            with open(agent_log_file, 'w', encoding='utf-8') as f:
                json.dump(existing_events, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self._write_error_log(f"Failed to write agent log: {str(e)}", event)
    
    def _write_error_log(self, error_message: str, event_data: Optional[Dict[str, Any]] = None):
        """Write error log"""
        try:
            error_log_file = self.errors_log_dir / f"errors_{datetime.now().strftime('%Y%m%d')}.json"
            
            error_entry = {
                "timestamp": self._get_timestamp(),
                "error_message": error_message,
                "event_data": event_data
            }
            
            if error_log_file.exists():
                with open(error_log_file, 'r', encoding='utf-8') as f:
                    existing_errors = json.load(f)
            else:
                existing_errors = []
            
            existing_errors.append(error_entry)
            
            with open(error_log_file, 'w', encoding='utf-8') as f:
                json.dump(existing_errors, f, indent=2, ensure_ascii=False)
        except:
            pass  # Silent fail for error logging
    
    def get_session_events(self) -> List[Dict[str, Any]]:
        """Get all events for current session"""
        return self.events.copy()
    
    def get_agent_events(self, agent_name: str) -> List[Dict[str, Any]]:
        """Get all events for specific agent"""
        return [event for event in self.events if event["agent_name"] == agent_name]
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Generate session summary statistics"""
        if not self.events:
            return {
                "session_id": self.session_id,
                "total_events": 0,
                "agents": [],
                "status": "no_events"
            }
        
        agent_stats = defaultdict(lambda: {"count": 0, "errors": 0, "warnings": 0})
        
        for event in self.events:
            agent = event["agent_name"]
            agent_stats[agent]["count"] += 1
            if event["status"] == "error":
                agent_stats[agent]["errors"] += 1
            elif event["status"] == "warning":
                agent_stats[agent]["warnings"] += 1
        
        return {
            "session_id": self.session_id,
            "start_time": self.events[0]["timestamp"],
            "end_time": self.events[-1]["timestamp"],
            "total_events": len(self.events),
            "agents": [
                {
                    "name": agent,
                    "event_count": stats["count"],
                    "errors": stats["errors"],
                    "warnings": stats["warnings"]
                }
                for agent, stats in agent_stats.items()
            ],
            "status": "completed"
        }


class AgriAssistCallback:
    """
    Callback handler for ADK and LangChain agents
    Routes events to JSON time-series logger
    """
    
    def __init__(self, logger: JSONTimeSeriesLogger, agent_name: str, agent_type: str = "adk"):
        """
        Initialize callback handler
        
        Args:
            logger: JSONTimeSeriesLogger instance
            agent_name: Name of the agent
            agent_type: 'adk' or 'langchain'
        """
        self.logger = logger
        self.agent_name = agent_name
        self.agent_type = agent_type
        self._start_times = {}
    
    def on_agent_start(self, input_data: Dict[str, Any]) -> str:
        """Called when agent starts processing"""
        event_id = self.logger.log_event(
            agent_name=self.agent_name,
            event_type="agent_start",
            data={"input": input_data},
            agent_type=self.agent_type,
            status="success"
        )["event_id"]
        
        self._start_times[event_id] = datetime.now(timezone.utc)
        return event_id
    
    def on_tool_call(self, tool_name: str, tool_input: Any, tool_output: Any, latency_ms: float):
        """Called when tool is invoked"""
        self.logger.log_event(
            agent_name=self.agent_name,
            event_type="tool_call",
            data={
                "tool_name": tool_name,
                "input": str(tool_input)[:500],  # Truncate long inputs
                "output": str(tool_output)[:500]
            },
            agent_type=self.agent_type,
            status="success",
            latency_ms=latency_ms
        )
    
    def on_llm_call(self, prompt: str, response: str, latency_ms: float):
        """Called when LLM is invoked"""
        self.logger.log_event(
            agent_name=self.agent_name,
            event_type="llm_call",
            data={
                "prompt": prompt[:300],  # Truncate
                "response": response[:300]
            },
            agent_type=self.agent_type,
            status="success",
            latency_ms=latency_ms
        )
    
    def on_validation(self, result: Dict[str, Any], confidence: float):
        """Called during validation"""
        self.logger.log_event(
            agent_name=self.agent_name,
            event_type="validation",
            data=result,
            agent_type=self.agent_type,
            status="success" if confidence >= 0.7 else "warning",
            confidence=confidence
        )
    
    def on_agent_end(self, output_data: Dict[str, Any], event_id: Optional[str] = None):
        """Called when agent completes"""
        latency_ms = None
        if event_id and event_id in self._start_times:
            elapsed = (datetime.now(timezone.utc) - self._start_times[event_id]).total_seconds() * 1000
            latency_ms = elapsed
            del self._start_times[event_id]
        
        self.logger.log_event(
            agent_name=self.agent_name,
            event_type="agent_end",
            data={"output": output_data},
            agent_type=self.agent_type,
            status="success",
            latency_ms=latency_ms
        )
    
    def on_error(self, error_message: str, error_data: Optional[Dict[str, Any]] = None):
        """Called when error occurs"""
        self.logger.log_event(
            agent_name=self.agent_name,
            event_type="error",
            data={"error_message": error_message, "error_data": error_data or {}},
            agent_type=self.agent_type,
            status="error"
        )
