// Auto-generated. Do not edit!

// (in-package xarm_pick_place.srv)


"use strict";

const _serializer = _ros_msg_utils.Serialize;
const _arraySerializer = _serializer.Array;
const _deserializer = _ros_msg_utils.Deserialize;
const _arrayDeserializer = _deserializer.Array;
const _finder = _ros_msg_utils.Find;
const _getByteLength = _ros_msg_utils.getByteLength;

//-----------------------------------------------------------


//-----------------------------------------------------------

class PlanBenchmarkRequest {
  constructor(initObj={}) {
    if (initObj === null) {
      // initObj === null is a special case for deserialization where we don't initialize fields
      this.x = null;
      this.y = null;
      this.z = null;
    }
    else {
      if (initObj.hasOwnProperty('x')) {
        this.x = initObj.x
      }
      else {
        this.x = 0.0;
      }
      if (initObj.hasOwnProperty('y')) {
        this.y = initObj.y
      }
      else {
        this.y = 0.0;
      }
      if (initObj.hasOwnProperty('z')) {
        this.z = initObj.z
      }
      else {
        this.z = 0.0;
      }
    }
  }

  static serialize(obj, buffer, bufferOffset) {
    // Serializes a message object of type PlanBenchmarkRequest
    // Serialize message field [x]
    bufferOffset = _serializer.float32(obj.x, buffer, bufferOffset);
    // Serialize message field [y]
    bufferOffset = _serializer.float32(obj.y, buffer, bufferOffset);
    // Serialize message field [z]
    bufferOffset = _serializer.float32(obj.z, buffer, bufferOffset);
    return bufferOffset;
  }

  static deserialize(buffer, bufferOffset=[0]) {
    //deserializes a message object of type PlanBenchmarkRequest
    let len;
    let data = new PlanBenchmarkRequest(null);
    // Deserialize message field [x]
    data.x = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [y]
    data.y = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [z]
    data.z = _deserializer.float32(buffer, bufferOffset);
    return data;
  }

  static getMessageSize(object) {
    return 12;
  }

  static datatype() {
    // Returns string type for a service object
    return 'xarm_pick_place/PlanBenchmarkRequest';
  }

  static md5sum() {
    //Returns md5sum for a message object
    return 'cc153912f1453b708d221682bc23d9ac';
  }

  static messageDefinition() {
    // Returns full string definition for message
    return `
    float32 x
    float32 y
    float32 z
    
    `;
  }

  static Resolve(msg) {
    // deep-construct a valid message object instance of whatever was passed in
    if (typeof msg !== 'object' || msg === null) {
      msg = {};
    }
    const resolved = new PlanBenchmarkRequest(null);
    if (msg.x !== undefined) {
      resolved.x = msg.x;
    }
    else {
      resolved.x = 0.0
    }

    if (msg.y !== undefined) {
      resolved.y = msg.y;
    }
    else {
      resolved.y = 0.0
    }

    if (msg.z !== undefined) {
      resolved.z = msg.z;
    }
    else {
      resolved.z = 0.0
    }

    return resolved;
    }
};

class PlanBenchmarkResponse {
  constructor(initObj={}) {
    if (initObj === null) {
      // initObj === null is a special case for deserialization where we don't initialize fields
      this.success = null;
      this.response_type = null;
      this.planning_time_s = null;
      this.angles_tried = null;
      this.message = null;
    }
    else {
      if (initObj.hasOwnProperty('success')) {
        this.success = initObj.success
      }
      else {
        this.success = false;
      }
      if (initObj.hasOwnProperty('response_type')) {
        this.response_type = initObj.response_type
      }
      else {
        this.response_type = '';
      }
      if (initObj.hasOwnProperty('planning_time_s')) {
        this.planning_time_s = initObj.planning_time_s
      }
      else {
        this.planning_time_s = 0.0;
      }
      if (initObj.hasOwnProperty('angles_tried')) {
        this.angles_tried = initObj.angles_tried
      }
      else {
        this.angles_tried = 0;
      }
      if (initObj.hasOwnProperty('message')) {
        this.message = initObj.message
      }
      else {
        this.message = '';
      }
    }
  }

  static serialize(obj, buffer, bufferOffset) {
    // Serializes a message object of type PlanBenchmarkResponse
    // Serialize message field [success]
    bufferOffset = _serializer.bool(obj.success, buffer, bufferOffset);
    // Serialize message field [response_type]
    bufferOffset = _serializer.string(obj.response_type, buffer, bufferOffset);
    // Serialize message field [planning_time_s]
    bufferOffset = _serializer.float32(obj.planning_time_s, buffer, bufferOffset);
    // Serialize message field [angles_tried]
    bufferOffset = _serializer.int32(obj.angles_tried, buffer, bufferOffset);
    // Serialize message field [message]
    bufferOffset = _serializer.string(obj.message, buffer, bufferOffset);
    return bufferOffset;
  }

  static deserialize(buffer, bufferOffset=[0]) {
    //deserializes a message object of type PlanBenchmarkResponse
    let len;
    let data = new PlanBenchmarkResponse(null);
    // Deserialize message field [success]
    data.success = _deserializer.bool(buffer, bufferOffset);
    // Deserialize message field [response_type]
    data.response_type = _deserializer.string(buffer, bufferOffset);
    // Deserialize message field [planning_time_s]
    data.planning_time_s = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [angles_tried]
    data.angles_tried = _deserializer.int32(buffer, bufferOffset);
    // Deserialize message field [message]
    data.message = _deserializer.string(buffer, bufferOffset);
    return data;
  }

  static getMessageSize(object) {
    let length = 0;
    length += _getByteLength(object.response_type);
    length += _getByteLength(object.message);
    return length + 17;
  }

  static datatype() {
    // Returns string type for a service object
    return 'xarm_pick_place/PlanBenchmarkResponse';
  }

  static md5sum() {
    //Returns md5sum for a message object
    return 'a499d1152df3b39fc1d9dc82f1aa3fae';
  }

  static messageDefinition() {
    // Returns full string definition for message
    return `
    bool success
    string response_type
    float32 planning_time_s
    int32 angles_tried
    string message
    
    
    `;
  }

  static Resolve(msg) {
    // deep-construct a valid message object instance of whatever was passed in
    if (typeof msg !== 'object' || msg === null) {
      msg = {};
    }
    const resolved = new PlanBenchmarkResponse(null);
    if (msg.success !== undefined) {
      resolved.success = msg.success;
    }
    else {
      resolved.success = false
    }

    if (msg.response_type !== undefined) {
      resolved.response_type = msg.response_type;
    }
    else {
      resolved.response_type = ''
    }

    if (msg.planning_time_s !== undefined) {
      resolved.planning_time_s = msg.planning_time_s;
    }
    else {
      resolved.planning_time_s = 0.0
    }

    if (msg.angles_tried !== undefined) {
      resolved.angles_tried = msg.angles_tried;
    }
    else {
      resolved.angles_tried = 0
    }

    if (msg.message !== undefined) {
      resolved.message = msg.message;
    }
    else {
      resolved.message = ''
    }

    return resolved;
    }
};

module.exports = {
  Request: PlanBenchmarkRequest,
  Response: PlanBenchmarkResponse,
  md5sum() { return '3d42a4995ca7ee955d9d17622539ced8'; },
  datatype() { return 'xarm_pick_place/PlanBenchmark'; }
};
