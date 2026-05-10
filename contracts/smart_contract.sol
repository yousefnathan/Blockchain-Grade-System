// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract StudentGrades {

    struct Student {
        string name;
        bool registered;
        string[] subjects;
        mapping(string => uint256) grades;
        mapping(string => bool) subjectExists; // FIX: Prevents duplicate subjects
    }

    mapping(address => Student) private students;

    address public owner;
    bool public paused;

    // ================= MODIFIERS =================
    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    modifier whenNotPaused() {
        require(!paused, "Contract paused");
        _;
    }

    // ================= EVENTS =================
    event UserRegistered(address indexed student, string name);
    event GradeAdded(address indexed student, string subject, uint256 grade);
    event BatchGradesAdded(uint256 count);
    event Paused();
    event Resumed();
    event OwnershipTransferred(address indexed oldOwner, address indexed newOwner);

    // ================= CONSTRUCTOR =================
    constructor() {
        owner = msg.sender;
        paused = false;
    }

    // ================= ADMIN =================
    function transferOwnership(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Invalid address");
        emit OwnershipTransferred(owner, newOwner);
        owner = newOwner;
    }

    function pause() external onlyOwner {
        paused = true;
        emit Paused();
    }

    function resume() external onlyOwner {
        paused = false;
        emit Resumed();
    }

    // ================= USER =================
    function registerUser(string calldata name) external whenNotPaused {
        require(!students[msg.sender].registered, "Already registered");
        require(bytes(name).length > 0, "Empty name");

        students[msg.sender].name = name;
        students[msg.sender].registered = true;

        emit UserRegistered(msg.sender, name);
    }

    // ================= GRADES =================
    
    // FIX 1: Changed 'external' to 'public' so it can be called internally by batchAddGrades
    function addGrade(
        address studentAddr,
        string calldata subject,
        uint256 grade
    ) public onlyOwner whenNotPaused {

        require(students[studentAddr].registered, "Not registered");
        require(bytes(subject).length > 0, "Empty subject");
        require(grade <= 100, "Invalid grade");

        // FIX: avoid duplicate subject & handle mapping default 0 issue
        if (!students[studentAddr].subjectExists[subject]) {
            students[studentAddr].subjects.push(subject);
            students[studentAddr].subjectExists[subject] = true;
        }

        students[studentAddr].grades[subject] = grade;

        emit GradeAdded(studentAddr, subject, grade);
    }

    function batchAddGrades(
        address[] calldata studentAddrs,
        string[] calldata subjects,
        uint256[] calldata grades
    ) external onlyOwner whenNotPaused {

        require(
            studentAddrs.length == subjects.length &&
            subjects.length == grades.length,
            "Length mismatch"
        );

        for (uint256 i = 0; i < studentAddrs.length; i++) {
            // FIX 2: Corrected typo 'addgrade' to 'addGrade'
            addGrade(studentAddrs[i], subjects[i], grades[i]); 
        }

        emit BatchGradesAdded(studentAddrs.length);
    }

    function getGrades(address studentAddr)
        external
        view
        returns (
            string memory name,
            string[] memory subjects,
            uint256[] memory gradeValues
        )
    {
        require(students[studentAddr].registered, "Not registered");

        Student storage s = students[studentAddr];

        name = s.name;
        subjects = s.subjects;

        gradeValues = new uint256[](subjects.length);

        for (uint256 i = 0; i < subjects.length; i++) {
            gradeValues[i] = s.grades[subjects[i]];
        }
    }

    // ================= HELPER =================
    function isRegistered(address studentAddr) external view returns (bool) {
        return students[studentAddr].registered;
    }
}