import type { ReactNode } from "react";
import { Button, type ButtonProps } from "@/components/ui/button";

export interface IconButtonProps extends Omit<ButtonProps, "children" | "size"> {
  label: string;
  icon: ReactNode;
  tooltip?: string;
}

export function IconButton({ label, icon, tooltip = label, ...props }: IconButtonProps) {
  return (
    <Button
      {...props}
      size="icon"
      aria-label={label}
      title={tooltip}
    >
      {icon}
    </Button>
  );
}
