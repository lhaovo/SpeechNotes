import React from 'react';

const Toast = ({ message, type, show }) => (
    show ? <div className={`toast ${type}`}>{message}</div> : null
);

export default Toast;

